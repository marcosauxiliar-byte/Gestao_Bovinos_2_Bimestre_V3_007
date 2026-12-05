// Manejo: lactação, reprodução, medicamentos, vermifugação e outros cuidados.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Bovino, Lista, Manejo as TManejo } from '../api/tipos'
import { FormManejo } from '../componentes/FormManejo'
import { SeletorBovinos } from '../componentes/SeletorBovinos'
import {
  Abas,
  Cabecalho,
  Carregando,
  DialogoMotivo,
  Mensagens,
  Painel,
  Selo,
  Tabela,
  useDados,
  usePaginaLocal,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { CATEGORIAS_MANEJO, data } from '../util/formato'

export default function Manejo() {
  const { pode } = useSessao()
  const [selecionados, setSelecionados] = useState<Map<string, Bovino>>(new Map())
  const [versao, setVersao] = useState(0)
  const bovino = selecionados.size === 1 ? [...selecionados.values()][0] : null

  return (
    <>
      <Cabecalho
        titulo="Manejo"
        descricao="Registros de lactação, reprodução, medicamentos, vermifugação e cuidados diários de cada bovino."
      />
      {pode('manejos.registrar') && (
        <Painel titulo="Registrar manejo">
          <SeletorBovinos selecionados={selecionados} aoMudar={setSelecionados} />
          {selecionados.size > 1 && (
            <Mensagens erro="O manejo é registrado por animal: mantenha apenas um bovino selecionado." />
          )}
          {bovino && (
            <>
              <h3 className="subtitulo">
                Bovino selecionado: <Link to={`/bovinos/${bovino.id}`}>{bovino.identificacao}</Link>
              </h3>
              <FormManejo bovinoId={bovino.id} aoSalvar={() => setVersao((v) => v + 1)} />
            </>
          )}
        </Painel>
      )}
      {pode('manejos.consultar') && <Registros versao={versao} />}
    </>
  )
}

function Registros({ versao }: { versao: number }) {
  const { pode } = useSessao()
  const [categoria, setCategoria] = useState('Todos')
  const [anular, setAnular] = useState<TManejo | null>(null)
  const [aviso, setAviso] = useState('')
  const [atual, setAtual] = useState(0)
  const lista = useDados(() => api.get<Lista<TManejo>>('/manejos').then((r) => r.itens), [versao, atual])
  const itens = (lista.dados ?? []).filter((m) => categoria === 'Todos' || m.categoria === categoria)
  const pag = usePaginaLocal(itens, 25)
  const contagem = (c: string) => (lista.dados ?? []).filter((m) => m.categoria === c && m.status === 'REGISTRADO').length

  return (
    <Painel titulo="Registros de manejo">
      <Abas
        ativa={categoria}
        aoMudar={(c) => {
          setCategoria(c)
          pag.irPara(1)
        }}
        abas={[{ id: 'Todos', rotulo: 'Todos' }, ...CATEGORIAS_MANEJO.map((c) => ({ id: c, rotulo: c, contador: contagem(c) }))]}
      />
      <Mensagens erro={lista.erro} sucesso={aviso} />
      {lista.carregando && !lista.dados ? (
        <Carregando />
      ) : (
        <Tabela
          itens={pag.visiveis}
          vazio="Nenhum manejo registrado nesta categoria."
          linhaClasse={(m) => (m.status === 'ANULADO' ? 'linha-anulada' : '')}
          colunas={[
            { titulo: 'Data', valor: (m) => data(m.data_manejo) },
            { titulo: 'Bovino', valor: (m) => <Link to={`/bovinos/${m.bovino_id}`}>{m.bovino_identificacao}</Link> },
            { titulo: 'Categoria', valor: (m) => m.categoria },
            { titulo: 'Descrição', valor: (m) => m.descricao },
            {
              titulo: 'Produto / dose',
              valor: (m) =>
                m.medicamento_nome
                  ? `${m.medicamento_nome}${m.dose ? ` · ${m.dose} ${m.unidade_dose ?? ''}` : ''}${m.via_aplicacao ? ` · ${m.via_aplicacao}` : ''}`
                  : '—',
            },
            { titulo: 'Responsável', valor: (m) => m.responsavel_email ?? '—' },
            {
              titulo: 'Situação',
              valor: (m) =>
                m.status === 'ANULADO' ? <Selo tom="cinza">Anulado</Selo> : <Selo tom="verde">Registrado</Selo>,
            },
          ]}
          acoes={
            pode('manejos.anular')
              ? (m) =>
                  m.status === 'REGISTRADO' ? (
                    <button type="button" className="action-button" onClick={() => setAnular(m)}>
                      Anular
                    </button>
                  ) : null
              : undefined
          }
        />
      )}
      {pag.controle}
      <DialogoMotivo
        titulo="Anular manejo"
        aberto={anular !== null}
        aoFechar={() => setAnular(null)}
        botao="Anular"
        descricao={<p>O registro permanece no histórico marcado como anulado.</p>}
        aoConfirmar={async (d) => {
          await api.post(`/manejos/${anular?.id}/anular`, d)
          setAviso('Manejo anulado.')
          setAtual((v) => v + 1)
          return true
        }}
      />
    </Painel>
  )
}
