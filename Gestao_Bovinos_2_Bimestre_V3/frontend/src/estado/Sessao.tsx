// Sessão do usuário: dados da conta, fazenda e permissões efetivas (validadas também no backend).
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, EVENTO_SESSAO_ENCERRADA, token } from '../api/cliente'
import type { Sessao } from '../api/tipos'

interface ValorSessao {
  sessao: Sessao | null
  carregando: boolean
  aviso: string
  gerente: boolean
  /** true se o usuário tem a permissão (o gerente tem todas). */
  pode: (permissao: string) => boolean
  /** true se tem ao menos uma das permissões. */
  podeAlguma: (...permissoes: string[]) => boolean
  entrar: (email: string, senha: string) => Promise<void>
  sair: () => Promise<void>
  recarregar: () => Promise<void>
}

const Contexto = createContext<ValorSessao | null>(null)

export function ProvedorSessao({ children }: { children: ReactNode }) {
  const [sessao, setSessao] = useState<Sessao | null>(null)
  const [carregando, setCarregando] = useState(() => token.obter() !== null)
  const [aviso, setAviso] = useState('')
  const navegar = useNavigate()

  const recarregar = useCallback(async () => {
    if (!token.obter()) {
      setSessao(null)
      return
    }
    try {
      setSessao(await api.get<Sessao>('/auth/sessao'))
    } catch {
      setSessao(null)
    }
  }, [])

  useEffect(() => {
    if (!token.obter()) return
    recarregar().finally(() => setCarregando(false))
  }, [recarregar])

  // Sessão revogada no servidor (acesso retirado, conta inativada, expiração): volta ao login.
  useEffect(() => {
    const aoEncerrar = (e: Event) => {
      setSessao(null)
      setAviso(String((e as CustomEvent).detail || 'Sua sessão foi encerrada. Entre novamente.'))
    }
    window.addEventListener(EVENTO_SESSAO_ENCERRADA, aoEncerrar)
    return () => window.removeEventListener(EVENTO_SESSAO_ENCERRADA, aoEncerrar)
  }, [])

  // Permissões podem mudar enquanto o usuário usa o sistema: revalida ao voltar para a aba.
  useEffect(() => {
    const aoFocar = () => {
      if (document.visibilityState === 'visible' && token.obter()) void recarregar()
    }
    document.addEventListener('visibilitychange', aoFocar)
    return () => document.removeEventListener('visibilitychange', aoFocar)
  }, [recarregar])

  const entrar = useCallback(async (email: string, senha: string) => {
    const r = await api.post<{ token: string }>('/auth/login', { email, senha })
    token.definir(r.token)
    setAviso('')
    setSessao(await api.get<Sessao>('/auth/sessao'))
  }, [])

  const sair = useCallback(async () => {
    try {
      await api.post('/auth/logout', {})
    } catch {
      /* sessão já encerrada no servidor */
    }
    token.limpar()
    setSessao(null)
    // Não reaproveitar a rota da conta anterior (ex.: ficha de um bovino) no próximo login.
    navegar('/', { replace: true })
  }, [navegar])

  const valor = useMemo<ValorSessao>(() => {
    const conjunto = new Set(sessao?.permissoes ?? [])
    const gerente = sessao?.usuario.perfil === 'gerente'
    const pode = (p: string) => gerente || conjunto.has(p)
    return {
      sessao,
      carregando,
      aviso,
      gerente,
      pode,
      podeAlguma: (...ps: string[]) => ps.some(pode),
      entrar,
      sair,
      recarregar,
    }
  }, [sessao, carregando, aviso, entrar, sair, recarregar])

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useSessao(): ValorSessao {
  const v = useContext(Contexto)
  if (!v) throw new Error('useSessao fora do ProvedorSessao')
  return v
}
