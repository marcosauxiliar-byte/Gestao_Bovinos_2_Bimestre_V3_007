// Executa o roteiro E2E completo com um banco de TESTES temporário (nunca o banco de produção).
//
//   cd frontend
//   npm run build          # o backend serve frontend/dist
//   node e2e/executar.mjs  # ou: npm run e2e
//
// Variáveis opcionais: E2E_PORTA (padrão 8077), E2E_PYTHON (padrão python), E2E_NAVEGADOR (Edge/Chrome).
// A saída (log e capturas de tela) fica em frontend/e2e/saida/ (ignorada pelo Git).
import { spawn } from 'node:child_process'
import { createWriteStream, existsSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

const AQUI = import.meta.dirname
const RAIZ = resolve(AQUI, '..', '..')
const PORTA = process.env.E2E_PORTA ?? '8077'
const BASE = `http://127.0.0.1:${PORTA}`
const SAIDA = join(AQUI, 'saida')
mkdirSync(SAIDA, { recursive: true })

if (!existsSync(join(RAIZ, 'frontend', 'dist', 'index.html'))) {
  console.error('frontend/dist não encontrado: execute "npm run build" antes do E2E.')
  process.exit(2)
}

const pastaBanco = mkdtempSync(join(tmpdir(), 'gb-e2e-banco-'))
const banco = join(pastaBanco, 'teste_e2e.sqlite3')
const logServidor = createWriteStream(join(SAIDA, 'servidor.log'))
const servidor = spawn(process.env.E2E_PYTHON ?? 'python', [join(RAIZ, 'backend', 'v4', 'servidor.py')], {
  cwd: RAIZ,
  env: {
    ...process.env,
    GB_DB_PATH: banco,
    HOST: '127.0.0.1',
    PORT: PORTA,
    GB_PBKDF2_ITERACOES: '100000', // mínimo aceito; acelera o teste
    // Recalcula as pendências da central de notificações a cada requisição (em produção: a cada 15 s).
    // Sem isso o roteiro veria notificações com até 15 s de atraso.
    GB_NOTIFICACOES_INTERVALO: '0',
    // SMTP propositalmente ausente: o convite é exibido ao gerente (envio MANUAL)
    SMTP_HOST: '',
  },
  stdio: ['ignore', 'pipe', 'pipe'],
})
servidor.stdout.pipe(logServidor)
servidor.stderr.pipe(logServidor)

function encerrar(codigo) {
  servidor.kill()
  setTimeout(() => {
    try {
      rmSync(pastaBanco, { recursive: true, force: true })
    } catch {
      /* arquivo ainda em uso no Windows: o sistema limpa a pasta temporária */
    }
    process.exit(codigo)
  }, 500)
}

let pronto = false
for (let i = 0; i < 50 && !pronto; i++) {
  await new Promise((r) => setTimeout(r, 200))
  try {
    pronto = (await fetch(`${BASE}/api/v4/saude`)).ok
  } catch {
    /* ainda iniciando */
  }
}
if (!pronto) {
  console.error(`Backend não respondeu em ${BASE} (veja ${join(SAIDA, 'servidor.log')}).`)
  encerrar(2)
} else {
  console.log(`Backend de testes em ${BASE} (banco temporário: ${banco})`)
  const roteiro = spawn(process.execPath, [join(AQUI, 'roteiro.mjs')], {
    env: { ...process.env, BASE },
    stdio: ['ignore', 'pipe', 'inherit'],
  })
  const log = createWriteStream(join(SAIDA, 'resultado.txt'))
  roteiro.stdout.on('data', (d) => {
    process.stdout.write(d)
    log.write(d)
  })
  roteiro.on('exit', (codigo) => {
    log.end()
    encerrar(codigo ?? 1)
  })
}
