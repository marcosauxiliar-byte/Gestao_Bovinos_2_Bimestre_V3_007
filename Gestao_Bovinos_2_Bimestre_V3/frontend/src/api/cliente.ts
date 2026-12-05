// Cliente HTTP da API V4 (/api/v4). Token de sessão no sessionStorage (encerra ao fechar o navegador).

const BASE = '/api/v4'
const CHAVE_TOKEN = 'gb_token'

export class ErroApi extends Error {
  readonly status: number
  constructor(mensagem: string, status: number) {
    super(mensagem)
    this.name = 'ErroApi'
    this.status = status
  }
}

export const token = {
  obter: () => sessionStorage.getItem(CHAVE_TOKEN),
  definir: (valor: string) => sessionStorage.setItem(CHAVE_TOKEN, valor),
  limpar: () => sessionStorage.removeItem(CHAVE_TOKEN),
}

/** Evento disparado quando a API responde 401 (sessão expirada ou acesso revogado). */
export const EVENTO_SESSAO_ENCERRADA = 'gb:sessao-encerrada'

type Metodo = 'GET' | 'POST' | 'PATCH' | 'PUT'

async function chamar<T>(metodo: Metodo, caminho: string, corpo?: unknown): Promise<T> {
  const cabecalhos: Record<string, string> = {}
  const t = token.obter()
  if (t) cabecalhos.Authorization = `Bearer ${t}`
  if (corpo !== undefined) cabecalhos['Content-Type'] = 'application/json'
  let resposta: Response
  try {
    resposta = await fetch(BASE + caminho, {
      method: metodo,
      headers: cabecalhos,
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
    })
  } catch {
    throw new ErroApi('Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente.', 0)
  }
  let dados: unknown = null
  try {
    dados = await resposta.json()
  } catch {
    dados = null
  }
  if (!resposta.ok) {
    const mensagem =
      dados && typeof dados === 'object' && 'error' in dados
        ? String((dados as { error: unknown }).error)
        : 'Erro inesperado ao comunicar com o servidor.'
    if (resposta.status === 401 && t) {
      token.limpar()
      window.dispatchEvent(new CustomEvent(EVENTO_SESSAO_ENCERRADA, { detail: mensagem }))
    }
    throw new ErroApi(mensagem, resposta.status)
  }
  return dados as T
}

export const api = {
  get: <T>(caminho: string) => chamar<T>('GET', caminho),
  post: <T>(caminho: string, corpo: unknown = {}) => chamar<T>('POST', caminho, corpo),
  patch: <T>(caminho: string, corpo: unknown) => chamar<T>('PATCH', caminho, corpo),
  put: <T>(caminho: string, corpo: unknown) => chamar<T>('PUT', caminho, corpo),
}

/** Monta a query string ignorando valores vazios. */
export function consulta(parametros: Record<string, string | number | boolean | undefined | null>): string {
  const p = new URLSearchParams()
  for (const [chave, valor] of Object.entries(parametros)) {
    if (valor !== undefined && valor !== null && valor !== '') p.set(chave, String(valor))
  }
  const texto = p.toString()
  return texto ? `?${texto}` : ''
}

export function mensagemDeErro(erro: unknown): string {
  if (erro instanceof ErroApi || erro instanceof Error) return erro.message
  return 'Erro inesperado.'
}
