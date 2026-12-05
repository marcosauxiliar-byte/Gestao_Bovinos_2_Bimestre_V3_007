// Mini cliente CDP (Chrome DevTools Protocol) para o Edge, sem dependências (Node 22: WebSocket global).
import { spawn } from 'node:child_process'
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

// Navegador baseado em Chromium (Edge ou Chrome). Use E2E_NAVEGADOR para indicar outro caminho.
const CANDIDATOS = [
  process.env.E2E_NAVEGADOR,
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/microsoft-edge',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].filter(Boolean)
const EDGE = CANDIDATOS.find((c) => existsSync(c)) ?? CANDIDATOS[0]
const espera = (ms) => new Promise((r) => setTimeout(r, ms))

export async function abrirNavegador(porta = 9333) {
  const perfil = mkdtempSync(join(tmpdir(), 'gb-e2e-'))
  const proc = spawn(EDGE, [
    '--headless=new', `--remote-debugging-port=${porta}`, `--user-data-dir=${perfil}`,
    '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--window-size=1366,900', 'about:blank',
  ], { stdio: 'ignore' })
  let alvo
  for (let i = 0; i < 50 && !alvo; i++) {
    await espera(200)
    try {
      const lista = await (await fetch(`http://127.0.0.1:${porta}/json/list`)).json()
      alvo = lista.find((t) => t.type === 'page')
    } catch { /* ainda iniciando */ }
  }
  if (!alvo) throw new Error('Edge não iniciou')
  const ws = new WebSocket(alvo.webSocketDebuggerUrl)
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j })
  return new Pagina(ws, proc)
}

const AJUDANTES = String.raw`
window.__gb = {
  raiz() { return document.querySelector('dialog[open]') || document },
  visivel(el) { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 },
  texto(el) { return (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim() },
  campo(rotulo) {
    const raiz = this.raiz()
    for (const l of raiz.querySelectorAll('label')) {
      const t = this.texto(l).replace(/\s*\*$/, '')
      if (t === rotulo && l.htmlFor) return document.getElementById(l.htmlFor)
    }
    for (const el of raiz.querySelectorAll('input,select,textarea'))
      if (el.getAttribute('aria-label') === rotulo || el.placeholder === rotulo) return el
    throw new Error('Campo não encontrado: ' + rotulo)
  },
  preencher(rotulo, valor) {
    const el = this.campo(rotulo)
    const proto = el instanceof HTMLSelectElement ? HTMLSelectElement.prototype
      : el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype
    if (el instanceof HTMLSelectElement && ![...el.options].some(o => o.value === valor)) {
      const op = [...el.options].find(o => o.text.startsWith(valor))
      if (!op) throw new Error('Opção não encontrada em ' + rotulo + ': ' + valor + ' | ' + [...el.options].map(o => o.text).join(' / '))
      valor = op.value
    }
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, valor)
    el.dispatchEvent(new Event('input', { bubbles: true }))
    el.dispatchEvent(new Event('change', { bubbles: true }))
    return true
  },
  clicar(texto, exato = false) {
    const raiz = this.raiz()
    const cands = [...raiz.querySelectorAll('button,a,[role=tab],label')].filter(e => this.visivel(e))
    const el = cands.find(e => this.texto(e) === texto) || (!exato && cands.find(e => this.texto(e).includes(texto)))
    if (!el) throw new Error('Elemento não encontrado: ' + texto)
    if (el.disabled) throw new Error('Elemento desabilitado: ' + texto)
    el.click()
    return this.texto(el)
  },
  marcar(rotulo) {
    const raiz = this.raiz()
    const l = [...raiz.querySelectorAll('label')].find(l => this.texto(l) === rotulo || this.texto(l).startsWith(rotulo))
    if (!l) throw new Error('Rótulo não encontrado: ' + rotulo)
    const i = l.querySelector('input') || document.getElementById(l.htmlFor)
    if (!i.checked) i.click()
    return true
  },
}
true`

class Pagina {
  constructor(ws, proc) {
    this.ws = ws
    this.proc = proc
    this.id = 0
    this.pendentes = new Map()
    this.consoleErros = []
    this.httpFalhas = []
    this.requisicoes = new Map()
    ws.onmessage = (m) => {
      const msg = JSON.parse(m.data)
      if (msg.id && this.pendentes.has(msg.id)) {
        const { r, j } = this.pendentes.get(msg.id)
        this.pendentes.delete(msg.id)
        if (msg.error) j(new Error(msg.error.message))
        else r(msg.result)
        return
      }
      if (msg.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(msg.params.type)) {
        this.consoleErros.push(`[console.${msg.params.type}] ` + msg.params.args.map((a) => a.value ?? a.description ?? '').join(' '))
      }
      if (msg.method === 'Runtime.exceptionThrown') {
        this.consoleErros.push('[exceção] ' + (msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text))
      }
      if (msg.method === 'Log.entryAdded' && msg.params.entry.level === 'error') {
        this.consoleErros.push(`[log] ${msg.params.entry.text} ${msg.params.entry.url ?? ''}`)
      }
      if (msg.method === 'Network.requestWillBeSent') {
        this.requisicoes.set(msg.params.requestId, `${msg.params.request.method} ${msg.params.request.url}`)
      }
      if (msg.method === 'Network.responseReceived' && msg.params.response.status >= 400) {
        this.httpFalhas.push(`${msg.params.response.status} ${this.requisicoes.get(msg.params.requestId) ?? msg.params.response.url}`)
      }
      if (msg.method === 'Network.loadingFailed' && !msg.params.canceled) {
        this.httpFalhas.push(`FALHA ${this.requisicoes.get(msg.params.requestId)} ${msg.params.errorText}`)
      }
    }
  }

  enviar(method, params = {}) {
    const id = ++this.id
    this.ws.send(JSON.stringify({ id, method, params }))
    return new Promise((r, j) => this.pendentes.set(id, { r, j }))
  }

  async iniciar() {
    await this.enviar('Page.enable')
    await this.enviar('Runtime.enable')
    await this.enviar('Log.enable')
    await this.enviar('Network.enable')
    await this.enviar('Page.addScriptToEvaluateOnNewDocument', { source: AJUDANTES })
  }

  async avaliar(expr) {
    const r = await this.enviar('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true })
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text)
    return r.result.value
  }

  async ir(url) {
    await this.enviar('Page.navigate', { url })
    await espera(400)
    await this.esperar(() => 'document.readyState === "complete" && !!window.__gb')
  }

  async esperar(cond, ms = 8000) {
    const expr = typeof cond === 'function' ? cond() : cond
    const fim = Date.now() + ms
    let ultimo
    while (Date.now() < fim) {
      try {
        if (await this.avaliar(expr)) return true
      } catch (e) { ultimo = e }
      await espera(120)
    }
    throw new Error(`Tempo esgotado aguardando: ${expr}${ultimo ? ' (' + ultimo.message + ')' : ''}`)
  }

  esperarTexto(t, ms) {
    return this.esperar(`document.body.innerText.includes(${JSON.stringify(t)})`, ms)
  }

  texto() { return this.avaliar('document.body.innerText') }
  preencher(rotulo, valor) { return this.avaliar(`__gb.preencher(${JSON.stringify(rotulo)}, ${JSON.stringify(String(valor))})`) }
  clicar(t, exato = false) { return this.avaliar(`__gb.clicar(${JSON.stringify(t)}, ${exato})`) }
  marcar(rotulo) { return this.avaliar(`__gb.marcar(${JSON.stringify(rotulo)})`) }

  async preencherTudo(campos) {
    for (const [k, v] of Object.entries(campos)) await this.preencher(k, v)
  }

  async tela(arquivo) {
    const r = await this.enviar('Page.captureScreenshot', { format: 'png' })
    writeFileSync(arquivo, Buffer.from(r.data, 'base64'))
  }

  async viewport(largura, altura, movel = false) {
    await this.enviar('Emulation.setDeviceMetricsOverride', { width: largura, height: altura, deviceScaleFactor: 1, mobile: movel })
  }

  fechar() {
    try { this.ws.close() } catch { /* */ }
    this.proc.kill()
  }
}

export { espera }
