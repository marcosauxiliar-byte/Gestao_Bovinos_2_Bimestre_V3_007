// Movimentação de pastos: primeira alocação, transferência individual/coletiva (atômica), histórico e estorno.
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Bovino, Lista, Movimentacao, Pasto } from '../api/tipos'
import { SeletorBovinos } from '../componentes/SeletorBovinos'
import {
  BarraOcupacao,
  Cabecalho,
  Campo,
  DialogoMotivo,
  Mensagens,
  Painel,
  Selo,
  Tabela,
  useAcao,
  useDados,
  usePaginaLocal,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { dadosDoFormulario, data, dataHora, hoje, ROTULO_MOVIMENTACAO } from '../util/formato'

export default function Movimentacoes() {
  const { pode } = useSessao()
  const [params] = useSearchParams()
  const pastos = useDados(() => api.get<Lista<Pasto>>('/pastos?ativo=true').then((r) => r.itens), [])
  const [versao, setVersao] = useState(0)
  const [selecionados, setSelecionados] = useState<Map<string, Bovino>>(new Map())
  const [destino, setDestino] = useState('')
  const [chave, setChave] = useState(0)
  const acao = useAcao()

  // Vindo da ficha do bovino ("Alocar em pasto"): já seleciona o animal.
  const bovinoUrl = params.get('bovino')
  useEffect(() => {
    if (!bovinoUrl) return
    api
      .get<Bovino>(`/bovinos/${bovinoUrl}`)
      .then((b) => setSelecionados(new Map([[b.id, b]])))
      .catch(() => undefined)
  }, [bovinoUrl])

  const pastoDestino = pastos.dados?.find((p) => p.id === destino)
  const jaNoDestino = [...selecionados.values()].filter((b) => b.pasto_id === destino).length
  const entrando = selecionados.size - jaNoDestino
  const vagas = pastoDestino ? pastoDestino.vagas : 0
  const excede = pastoDestino !== undefined && entrando > vagas

  return (
    <>
      <Cabecalho
        titulo="Movimentação de pastos"
        descricao="Primeira alocação de bovinos pendentes e transferências individuais ou coletivas entre pastos."
      />

      {pode('movimentacoes.registrar') && (
        <Painel titulo="Nova movimentação">
          <ol className="passos">
            <li>Pesquise e selecione os bovinos (é possível selecionar vários).</li>
            <li>Escolha o pasto de destino, a data e o motivo.</li>
            <li>Confirme: a operação coletiva é atômica — ou todos são movimentados, ou nenhum.</li>
          </ol>
          <SeletorBovinos selecionados={selecionados} aoMudar={setSelecionados} pastos={pastos.dados ?? []} />
          <form
            key={chave}
            className="form-grid"
            onSubmit={async (e) => {
              e.preventDefault()
              if (!selecionados.size) return acao.setErro('Selecione ao menos um bovino.')
              const d = dadosDoFormulario(e.currentTarget)
              const r = await acao.executar(
                () =>
                  api.post<{ quantidade: number }>('/movimentacoes', {
                    ...d,
                    bovino_ids: [...selecionados.keys()],
                  }),
              )
              if (r) {
                acao.setSucesso(`${r.quantidade} bovino(s) movimentado(s) para ${pastoDestino?.nome}.`)
                setSelecionados(new Map())
                setDestino('')
                setChave((c) => c + 1)
                setVersao((v) => v + 1)
                void pastos.recarregar()
              }
            }}
          >
            <Campo
              nome="pasto_destino_id"
              rotulo="Pasto de destino"
              obrigatorio
              aoMudar={setDestino}
              opcoes={(pastos.dados ?? []).map((p) => ({
                valor: p.id,
                rotulo: `${p.nome} — ${p.vagas > 0 ? `${p.vagas} vaga(s)` : 'lotado'}`,
              }))}
              vazio={pastos.dados?.length ? 'Selecione' : 'Nenhum pasto ativo cadastrado'}
            />
            <Campo nome="data_movimentacao" rotulo="Data" tipo="date" max={hoje()} valor={hoje()} obrigatorio />
            <Campo nome="motivo" rotulo="Motivo" obrigatorio largo maxLength={300} placeholder="Ex.: rodízio de pastagem" />
            {pastoDestino && (
              <div className="form-group-wide resumo-capacidade">
                <BarraOcupacao ocupacao={pastoDestino.ocupacao} capacidade={pastoDestino.capacidade} />
                <p className={excede ? 'texto-erro' : 'texto-secundario'}>
                  {entrando} bovino(s) entrando · {vagas} vaga(s) disponível(is)
                  {jaNoDestino > 0 && ` · ${jaNoDestino} já está(ão) neste pasto (serão recusados)`}
                  {excede && ' — capacidade insuficiente.'}
                </p>
              </div>
            )}
            <div className="form-actions">
              <button className="primary-button" disabled={acao.ocupado || !selecionados.size || excede}>
                {acao.ocupado ? 'Movimentando…' : `Movimentar ${selecionados.size || ''} bovino(s)`}
              </button>
            </div>
            <div className="form-group-wide">
              <Mensagens erro={acao.erro} sucesso={acao.sucesso} />
            </div>
          </form>
        </Painel>
      )}

      {pode('movimentacoes.consultar') && <Historico versao={versao} aoEstornar={() => {
        setVersao((v) => v + 1)
        void pastos.recarregar()
      }} />}
    </>
  )
}

function Historico({ versao, aoEstornar }: { versao: number; aoEstornar: () => void }) {
  const { pode } = useSessao()
  const movs = useDados(() => api.get<Lista<Movimentacao>>('/movimentacoes').then((r) => r.itens), [versao])
  const [estornar, setEstornar] = useState<Movimentacao | null>(null)
  const [filtro, setFiltro] = useState('')
  const filtradas = (movs.dados ?? []).filter(
    (m) =>
      !filtro ||
      [m.bovino_identificacao, m.pasto_origem_nome, m.pasto_destino_nome, m.motivo].join(' ').toLowerCase().includes(filtro.toLowerCase()),
  )
  const pag = usePaginaLocal(filtradas, 20)
  const estornadas = new Set((movs.dados ?? []).map((m) => m.movimentacao_estornada_id).filter(Boolean))

  return (
    <Painel titulo="Histórico de movimentações">
      <div className="filters">
        <input
          className="search-input"
          aria-label="Filtrar histórico"
          placeholder="Filtrar por bovino, pasto ou motivo"
          value={filtro}
          onChange={(e) => {
            setFiltro(e.target.value)
            pag.irPara(1)
          }}
        />
      </div>
      <Mensagens erro={movs.erro} />
      <Tabela
        itens={pag.visiveis}
        vazio="Nenhuma movimentação registrada."
        linhaClasse={(m) => (estornadas.has(m.id) ? 'linha-anulada' : '')}
        colunas={[
          { titulo: 'Data', valor: (m) => data(m.data_movimentacao) },
          { titulo: 'Bovino', valor: (m) => m.bovino_identificacao },
          {
            titulo: 'Tipo',
            valor: (m) => (
              <>
                {ROTULO_MOVIMENTACAO[m.tipo] ?? m.tipo}
                {m.lote_id && <small className="texto-secundario"> (coletiva)</small>}
                {estornadas.has(m.id) && <> <Selo tom="cinza">Estornada</Selo></>}
              </>
            ),
          },
          { titulo: 'Origem', valor: (m) => m.pasto_origem_nome ?? '—' },
          { titulo: 'Destino', valor: (m) => m.pasto_destino_nome ?? '—' },
          { titulo: 'Motivo', valor: (m) => m.motivo ?? '—' },
          { titulo: 'Registrado', valor: (m) => `${dataHora(m.ocorrido_em)}${m.responsavel_email ? ` · ${m.responsavel_email}` : ''}` },
        ]}
        acoes={
          pode('movimentacoes.estornar')
            ? (m) =>
                (m.tipo === 'ALOCACAO' || m.tipo === 'TRANSFERENCIA') && !estornadas.has(m.id) ? (
                  <button type="button" className="action-button" onClick={() => setEstornar(m)}>
                    Estornar
                  </button>
                ) : null
            : undefined
        }
      />
      {pag.controle}
      <DialogoMotivo
        titulo="Estornar movimentação"
        aberto={estornar !== null}
        aoFechar={() => setEstornar(null)}
        botao="Estornar"
        descricao={
          <p>
            O bovino <strong>{estornar?.bovino_identificacao}</strong> volta para{' '}
            <strong>{estornar?.pasto_origem_nome ?? 'pendente de alocação'}</strong>. Somente a última movimentação do animal
            pode ser estornada; o registro original é mantido.
          </p>
        }
        aoConfirmar={async (d) => {
          await api.post(`/movimentacoes/${estornar?.id}/estornar`, d)
          aoEstornar()
          return true
        }}
      />
    </Painel>
  )
}
