// Rotas da aplicação. Cada rota exige a permissão correspondente (o backend valida novamente).
import { Component, lazy, Suspense } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Layout, useMenuPermitido } from './componentes/Layout'
import { Carregando } from './componentes/ui'
import { ProvedorSessao, useSessao } from './estado/Sessao'
import Acesso from './paginas/Acesso'

const Painel = lazy(() => import('./paginas/Painel'))
const Bovinos = lazy(() => import('./paginas/Bovinos'))
const NovoBovino = lazy(() => import('./paginas/Bovinos').then((m) => ({ default: m.NovoBovino })))
const FichaBovino = lazy(() => import('./paginas/FichaBovino'))
const Manejo = lazy(() => import('./paginas/Manejo'))
const Vacinacoes = lazy(() => import('./paginas/Vacinacoes'))
const TiposVacina = lazy(() => import('./paginas/Cadastros').then((m) => ({ default: m.TiposVacina })))
const Medicamentos = lazy(() => import('./paginas/Cadastros').then((m) => ({ default: m.Medicamentos })))
const Pastos = lazy(() => import('./paginas/Pastos'))
const Movimentacoes = lazy(() => import('./paginas/Movimentacoes'))
const Historico = lazy(() => import('./paginas/Historico'))
const Funcionarios = lazy(() => import('./paginas/Funcionarios'))
const NovoFuncionario = lazy(() => import('./paginas/Funcionarios').then((m) => ({ default: m.NovoFuncionario })))
const DetalheFuncionario = lazy(() => import('./paginas/Funcionarios').then((m) => ({ default: m.DetalheFuncionario })))
const Atividades = lazy(() => import('./paginas/Atividades'))
const Notificacoes = lazy(() => import('./paginas/Notificacoes'))
const Configuracoes = lazy(() => import('./paginas/Configuracoes'))

/** Evita tela branca: qualquer erro de renderização mostra uma mensagem e permite voltar. */
class LimiteErro extends Component<{ children: ReactNode }, { erro: Error | null }> {
  state = { erro: null as Error | null }
  static getDerivedStateFromError(erro: Error) {
    return { erro }
  }
  componentDidCatch(erro: Error, info: ErrorInfo) {
    console.error('Erro de interface:', erro, info.componentStack)
  }
  render() {
    if (!this.state.erro) return this.props.children
    return (
      <div className="panel erro-tela" role="alert">
        <h1>Algo deu errado nesta tela</h1>
        <p>{this.state.erro.message}</p>
        <button type="button" className="primary-button" onClick={() => location.assign('/')}>
          Voltar ao início
        </button>
      </div>
    )
  }
}

/** Rota protegida: exige ao menos uma das permissões (ou ser gerente). */
function Exige({ permissoes, gerente: soGerente, children }: { permissoes?: string[]; gerente?: boolean; children: ReactNode }) {
  const { podeAlguma, gerente } = useSessao()
  const permitido = soGerente ? gerente : !permissoes || podeAlguma(...permissoes)
  if (!permitido) return <SemPermissao />
  return <>{children}</>
}

function SemPermissao() {
  return (
    <div className="panel">
      <h1>Acesso não autorizado</h1>
      <p>Você não tem permissão para esta área. Solicite ao gerente, se necessário.</p>
      <Link to="/" className="secondary-button">
        Ir para o início
      </Link>
    </div>
  )
}

function NaoEncontrada() {
  return (
    <div className="panel">
      <h1>Página não encontrada</h1>
      <Link to="/" className="secondary-button">
        Ir para o início
      </Link>
    </div>
  )
}

/** Início: o painel, ou o primeiro módulo autorizado se o usuário não puder ver o painel. */
function Inicio() {
  const { pode } = useSessao()
  const menu = useMenuPermitido()
  if (pode('painel.consultar')) return <Painel />
  const primeiro = menu.find((m) => m.para !== '/')
  return primeiro ? <Navigate to={primeiro.para} replace /> : <SemPermissao />
}

function Rotas() {
  const { sessao, carregando } = useSessao()
  const local = useLocation()
  if (carregando) return <Carregando texto="Verificando sessão…" />
  if (!sessao) return <Acesso />
  return (
    <Layout>
      <LimiteErro key={local.pathname}>
        <Suspense fallback={<Carregando />}>
          <Routes>
            <Route path="/" element={<Inicio />} />
            <Route path="/bovinos" element={<Exige permissoes={['bovinos.consultar']}><Bovinos /></Exige>} />
            <Route path="/bovinos/novo" element={<Exige permissoes={['bovinos.cadastrar']}><NovoBovino /></Exige>} />
            <Route path="/bovinos/:id" element={<Exige permissoes={['bovinos.consultar']}><FichaBovino /></Exige>} />
            <Route path="/manejo" element={<Exige permissoes={['manejos.consultar', 'manejos.registrar']}><Manejo /></Exige>} />
            <Route
              path="/vacinacoes"
              element={<Exige permissoes={['vacinacoes.consultar', 'vacinacoes.agendar', 'vacinacoes.aplicar']}><Vacinacoes /></Exige>}
            />
            <Route path="/tipos-vacina" element={<Exige permissoes={['vacinas.consultar']}><TiposVacina key="vacinas" /></Exige>} />
            <Route path="/medicamentos" element={<Exige permissoes={['medicamentos.consultar']}><Medicamentos key="medicamentos" /></Exige>} />
            <Route path="/pastos" element={<Exige permissoes={['pastos.consultar']}><Pastos /></Exige>} />
            <Route
              path="/movimentacoes"
              element={<Exige permissoes={['movimentacoes.consultar', 'movimentacoes.registrar']}><Movimentacoes /></Exige>}
            />
            <Route path="/historico" element={<Exige permissoes={['historico.consultar']}><Historico /></Exige>} />
            <Route path="/funcionarios" element={<Exige gerente><Funcionarios /></Exige>} />
            <Route path="/funcionarios/novo" element={<Exige gerente><NovoFuncionario /></Exige>} />
            <Route path="/funcionarios/:id" element={<Exige gerente><DetalheFuncionario /></Exige>} />
            <Route path="/atividades" element={<Exige permissoes={['atividades.consultar', 'atividades.concluir', 'atividades.cadastrar']}><Atividades /></Exige>} />
            <Route path="/notificacoes" element={<Exige permissoes={['notificacoes.consultar']}><Notificacoes /></Exige>} />
            <Route path="/configuracoes" element={<Configuracoes />} />
            <Route path="*" element={<NaoEncontrada />} />
          </Routes>
        </Suspense>
      </LimiteErro>
    </Layout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <ProvedorSessao>
        <Rotas />
      </ProvedorSessao>
    </BrowserRouter>
  )
}
