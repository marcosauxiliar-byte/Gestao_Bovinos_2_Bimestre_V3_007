// Estrutura da aplicação: menu lateral (só itens autorizados), barra superior e sino de notificações.
import { useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { api } from '../api/cliente'
import type { ContadorNotificacoes } from '../api/tipos'
import { useSessao } from '../estado/Sessao'

export interface ItemMenu {
  para: string
  rotulo: string
  icone: string
  /** Basta uma destas permissões para ver o item. Vazio: só o gerente. */
  permissoes: string[]
  somenteGerente?: boolean
}

export const MENU: ItemMenu[] = [
  { para: '/', rotulo: 'Painel de controle', icone: '📊', permissoes: ['painel.consultar'] },
  { para: '/bovinos', rotulo: 'Bovinos', icone: '🐮', permissoes: ['bovinos.consultar'] },
  { para: '/manejo', rotulo: 'Manejo', icone: '🩺', permissoes: ['manejos.consultar', 'manejos.registrar'] },
  {
    para: '/vacinacoes',
    rotulo: 'Vacinações',
    icone: '💉',
    permissoes: ['vacinacoes.consultar', 'vacinacoes.agendar', 'vacinacoes.aplicar'],
  },
  { para: '/tipos-vacina', rotulo: 'Tipos de vacina', icone: '🧪', permissoes: ['vacinas.consultar'] },
  { para: '/medicamentos', rotulo: 'Medicamentos', icone: '💊', permissoes: ['medicamentos.consultar'] },
  { para: '/pastos', rotulo: 'Pastos', icone: '🌱', permissoes: ['pastos.consultar'] },
  {
    para: '/movimentacoes',
    rotulo: 'Movimentação de pastos',
    icone: '🔀',
    permissoes: ['movimentacoes.consultar', 'movimentacoes.registrar'],
  },
  { para: '/historico', rotulo: 'Histórico', icone: '📋', permissoes: ['historico.consultar'] },
  { para: '/funcionarios', rotulo: 'Funcionários', icone: '👥', permissoes: [], somenteGerente: true },
  { para: '/atividades', rotulo: 'Atividades', icone: '✅', permissoes: ['atividades.consultar', 'atividades.concluir'] },
  { para: '/notificacoes', rotulo: 'Notificações', icone: '🔔', permissoes: ['notificacoes.consultar'] },
  { para: '/configuracoes', rotulo: 'Configurações', icone: '⚙️', permissoes: ['*'] },
]

// eslint-disable-next-line react-refresh/only-export-components
export function useMenuPermitido(): ItemMenu[] {
  const { gerente, podeAlguma } = useSessao()
  return MENU.filter((m) => (m.somenteGerente ? gerente : m.permissoes[0] === '*' || podeAlguma(...m.permissoes)))
}

const INTERVALO_SINO_MS = 60_000

/** Evento para atualizar o contador do sino após marcar notificações como lidas. */
export const EVENTO_NOTIFICACOES = 'gb:notificacoes-alteradas'

function Sino() {
  const { pode } = useSessao()
  const permitido = pode('notificacoes.consultar')
  const [contador, setContador] = useState<ContadorNotificacoes | null>(null)

  const atualizar = useCallback(async () => {
    if (!permitido || document.visibilityState !== 'visible') return
    try {
      setContador(await api.get<ContadorNotificacoes>('/notificacoes/contador'))
    } catch {
      /* contador é auxiliar: falha silenciosa */
    }
  }, [permitido])

  const local = useLocation()
  useEffect(() => {
    void atualizar()
  }, [atualizar, local.pathname])

  useEffect(() => {
    const t = window.setInterval(() => void atualizar(), INTERVALO_SINO_MS)
    const aoAlterar = () => void atualizar()
    window.addEventListener(EVENTO_NOTIFICACOES, aoAlterar)
    document.addEventListener('visibilitychange', aoAlterar)
    return () => {
      window.clearInterval(t)
      window.removeEventListener(EVENTO_NOTIFICACOES, aoAlterar)
      document.removeEventListener('visibilitychange', aoAlterar)
    }
  }, [atualizar])

  if (!permitido) return null
  const n = contador?.nao_lidas ?? 0
  const altas = contador?.por_prioridade.ALTA ?? 0
  return (
    <NavLink
      to="/notificacoes"
      className="sino"
      aria-label={`Notificações: ${n} não lida(s)${altas ? `, ${altas} de prioridade alta` : ''}`}
      title="Central de notificações"
    >
      <span aria-hidden="true">🔔</span>
      {n > 0 && <span className={`sino-contador${altas ? ' sino-alta' : ''}`}>{n > 99 ? '99+' : n}</span>}
    </NavLink>
  )
}

export function Layout({ children }: { children: ReactNode }) {
  const { sessao, sair, gerente } = useSessao()
  const menu = useMenuPermitido()
  const [menuAberto, setMenuAberto] = useState(false)
  const local = useLocation()

  useEffect(() => setMenuAberto(false), [local.pathname])

  return (
    <div className={`app${menuAberto ? ' menu-aberto' : ''}`}>
      <aside className="sidebar" aria-label="Menu principal">
        <div className="logo">
          <span className="logo-icon" aria-hidden="true">
            🐄
          </span>
          <span>Gestão de Bovinos</span>
        </div>
        <nav>
          {menu.map((m) => (
            <NavLink key={m.para} to={m.para} end={m.para === '/'} className="menu-item">
              <span aria-hidden="true">{m.icone}</span> {m.rotulo}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-rodape">
          <strong>{sessao?.usuario.nome}</strong>
          <span>{gerente ? 'Gerente' : 'Funcionário'}</span>
          <button type="button" className="menu-item sair" onClick={() => void sair()}>
            <span aria-hidden="true">🚪</span> Sair
          </button>
        </div>
      </aside>
      <div className="sidebar-fundo" onClick={() => setMenuAberto(false)} aria-hidden="true" />
      <div className="principal">
        <header className="topbar">
          <button
            type="button"
            className="icon-button menu-toggle"
            aria-label={menuAberto ? 'Fechar menu' : 'Abrir menu'}
            aria-expanded={menuAberto}
            onClick={() => setMenuAberto(!menuAberto)}
          >
            ☰
          </button>
          <div className="topbar-fazenda">
            <span aria-hidden="true">🏡</span> {sessao?.fazenda.nome}
          </div>
          <Sino />
        </header>
        <main className="content">{children}</main>
      </div>
    </div>
  )
}
