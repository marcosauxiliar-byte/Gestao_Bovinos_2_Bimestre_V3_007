// Vacinações: aplicação direta e agendamento (individual ou coletivo), agendadas, aplicadas e reforços.
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Bovino, Indicadores, Lista, Pasto, TipoVacina, Vacinacao } from '../api/tipos'
import { SeletorBovinos } from '../componentes/SeletorBovinos'
import {
  Abas,
  Cabecalho,
  Campo,
  Carregando,
  DialogoMotivo,
  Mensagens,
  Painel,
  Selo,
  Tabela,
  Vazio,
  useAcao,
  useDados,
  usePaginaLocal,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { dadosDoFormulario, data, hoje } from '../util/formato'

type Aba = 'registrar' | 'agendadas' | 'aplicadas' | 'reforcos'

export default function Vacinacoes() {
  const { pode } = useSessao()
  const [params, setParams] = useSearchParams()
  const vacinas = useDados(() => api.get<Lista<TipoVacina>>('/tipos-vacina?ativo=true').then((r) => r.itens), [])
  const podeRegistrar = pode('vacinacoes.aplicar') || pode('vacinacoes.agendar')
  const abas = [
    ...(podeRegistrar ? [{ id: 'registrar' as Aba, rotulo: 'Vacinar / agendar' }] : []),
    ...(pode('vacinacoes.consultar')
      ? [
          { id: 'agendadas' as Aba, rotulo: 'Pendentes (agendadas)' },
          { id: 'aplicadas' as Aba, rotulo: 'Vacinados (aplicadas)' },
        ]
      : []),
    ...(pode('vacinacoes.consultar') && pode('painel.consultar') ? [{ id: 'reforcos' as Aba, rotulo: 'Reforços' }] : []),
  ]
  const pedida = params.get('aba') as Aba | null
  const aba: Aba = pedida && abas.some((a) => a.id === pedida) ? pedida : abas[0]?.id ?? 'agendadas'
  const [versao, setVersao] = useState(0)

  return (
    <>
      <Cabecalho titulo="Vacinações" descricao="Controle sanitário: aplicação, agendamento, pendências e reforços." />
      <Abas<Aba>
        abas={abas}
        ativa={aba}
        aoMudar={(a) => {
          const p = new URLSearchParams()
          p.set('aba', a)
          setParams(p)
        }}
      />
      {aba === 'registrar' && (
        <Registrar vacinas={vacinas.dados ?? []} aoSalvar={() => setVersao((v) => v + 1)} />
      )}
      {aba === 'agendadas' && (
        <ListaVacinacoes status="PENDENTE" vacinas={vacinas.dados ?? []} versao={versao} aoAlterar={() => setVersao((v) => v + 1)} somenteAtrasadas={params.get('atrasadas') === '1'} />
      )}
      {aba === 'aplicadas' && (
        <ListaVacinacoes status="APLICADA" vacinas={vacinas.dados ?? []} versao={versao} aoAlterar={() => setVersao((v) => v + 1)} />
      )}
      {aba === 'reforcos' && <Reforcos />}
    </>
  )
}

function Registrar({ vacinas, aoSalvar }: { vacinas: TipoVacina[]; aoSalvar: () => void }) {
  const { pode } = useSessao()
  const [modo, setModo] = useState<'aplicar' | 'agendar'>(pode('vacinacoes.aplicar') ? 'aplicar' : 'agendar')
  const [selecionados, setSelecionados] = useState<Map<string, Bovino>>(new Map())
  const [chave, setChave] = useState(0)
  const pastos = useDados(
    pode('pastos.consultar') || pode('movimentacoes.registrar') ? () => api.get<Lista<Pasto>>('/pastos?ativo=true').then((r) => r.itens) : null,
    [],
  )
  const acao = useAcao()

  return (
    <Painel titulo={modo === 'aplicar' ? 'Registrar aplicação' : 'Agendar vacinação'}>
      <div className="alternador" role="radiogroup" aria-label="Tipo de registro">
        {pode('vacinacoes.aplicar') && (
          <label>
            <input type="radio" name="modo" checked={modo === 'aplicar'} onChange={() => setModo('aplicar')} /> Aplicação direta
            (vacina já aplicada)
          </label>
        )}
        {pode('vacinacoes.agendar') && (
          <label>
            <input type="radio" name="modo" checked={modo === 'agendar'} onChange={() => setModo('agendar')} /> Agendar para uma
            data futura
          </label>
        )}
      </div>
      {vacinas.length === 0 && (
        <Mensagens erro="Nenhum tipo de vacina ativo. Cadastre em Tipos de vacina antes de registrar vacinações." />
      )}
      <SeletorBovinos selecionados={selecionados} aoMudar={setSelecionados} pastos={pastos.dados ?? []} />
      <form
        key={chave}
        className="form-grid"
        onSubmit={async (e) => {
          e.preventDefault()
          if (!selecionados.size) return acao.setErro('Selecione ao menos um bovino.')
          const d = { ...dadosDoFormulario(e.currentTarget), bovino_ids: [...selecionados.keys()] }
          const r = await acao.executar(() =>
            api.post<{ quantidade: number }>(modo === 'aplicar' ? '/vacinacoes/aplicacoes' : '/vacinacoes/agendamentos', d),
          )
          if (r) {
            acao.setSucesso(
              `${r.quantidade} ${modo === 'aplicar' ? 'aplicação(ões) registrada(s)' : 'agendamento(s) criado(s)'}.`,
            )
            setSelecionados(new Map())
            setChave((c) => c + 1)
            aoSalvar()
          }
        }}
      >
        <Campo
          nome="tipo_vacina_id"
          rotulo="Vacina"
          obrigatorio
          opcoes={vacinas.map((v) => ({
            valor: v.id,
            rotulo: `${v.nome}${v.intervalo_reforco_dias ? ` (reforço ${v.intervalo_reforco_dias} d)` : ''}`,
          }))}
        />
        {modo === 'aplicar' ? (
          <>
            <Campo nome="data_aplicacao" rotulo="Data de aplicação" tipo="date" obrigatorio max={hoje()} valor={hoje()} />
            <Campo nome="dose" rotulo="Dose" maxLength={40} placeholder="Ex.: 2 mL" />
            <Campo nome="lote_produto" rotulo="Lote do produto" maxLength={60} />
          </>
        ) : (
          <Campo nome="data_prevista" rotulo="Data prevista" tipo="date" obrigatorio min={hoje()} />
        )}
        <Campo nome="observacoes" rotulo="Observações" multilinha largo maxLength={500} />
        <p className="nota form-group-wide">
          {modo === 'aplicar'
            ? 'Se o bovino tiver agendamento pendente desta vacina, ele é baixado automaticamente. O reforço é calculado pela periodicidade da vacina.'
            : 'Cada bovino só pode ter um agendamento pendente por vacina.'}
        </p>
        <div className="form-actions">
          <button className="primary-button" disabled={acao.ocupado || !selecionados.size}>
            {acao.ocupado ? 'Salvando…' : `${modo === 'aplicar' ? 'Registrar aplicação' : 'Agendar'} (${selecionados.size})`}
          </button>
        </div>
        <div className="form-group-wide">
          <Mensagens erro={acao.erro} sucesso={acao.sucesso} />
        </div>
      </form>
    </Painel>
  )
}

function ListaVacinacoes({
  status,
  vacinas,
  versao,
  aoAlterar,
  somenteAtrasadas = false,
}: {
  status: 'PENDENTE' | 'APLICADA'
  vacinas: TipoVacina[]
  versao: number
  aoAlterar: () => void
  somenteAtrasadas?: boolean
}) {
  const { pode } = useSessao()
  const [vacina, setVacina] = useState('')
  const [filtro, setFiltro] = useState('')
  const [atrasadas, setAtrasadas] = useState(somenteAtrasadas)
  const lista = useDados(
    () => api.get<Lista<Vacinacao>>(`/vacinacoes?status=${status}${vacina ? `&tipo_vacina_id=${vacina}` : ''}`).then((r) => r.itens),
    [status, vacina, versao],
  )
  const [aplicar, setAplicar] = useState<Vacinacao | null>(null)
  const [cancelar, setCancelar] = useState<Vacinacao | null>(null)
  const [anular, setAnular] = useState<Vacinacao | null>(null)
  const [aviso, setAviso] = useState('')
  const h = hoje()
  const itens = (lista.dados ?? [])
    .filter((v) => !filtro || v.bovino_identificacao.toLowerCase().includes(filtro.toLowerCase()))
    .filter((v) => !atrasadas || (v.data_prevista !== null && v.data_prevista < h))
  const pag = usePaginaLocal(itens, 25)
  const pendente = status === 'PENDENTE'

  return (
    <Painel titulo={pendente ? 'Bovinos com vacinação pendente' : 'Bovinos vacinados'}>
      <div className="filters">
        <select aria-label="Vacina" value={vacina} onChange={(e) => setVacina(e.target.value)}>
          <option value="">Todas as vacinas</option>
          {vacinas.map((v) => (
            <option key={v.id} value={v.id}>
              {v.nome}
            </option>
          ))}
        </select>
        <input
          className="search-input"
          aria-label="Filtrar por bovino"
          placeholder="Filtrar por identificação"
          value={filtro}
          onChange={(e) => setFiltro(e.target.value)}
        />
        {pendente && (
          <label className="check-inline">
            <input type="checkbox" checked={atrasadas} onChange={(e) => setAtrasadas(e.target.checked)} /> Somente atrasadas
          </label>
        )}
      </div>
      <Mensagens erro={lista.erro} sucesso={aviso} />
      {lista.carregando && !lista.dados ? (
        <Carregando />
      ) : (
        <Tabela
          itens={pag.visiveis}
          vazio={pendente ? 'Nenhuma vacinação pendente.' : 'Nenhuma aplicação registrada.'}
          linhaClasse={(v) => (pendente ? (v.data_prevista && v.data_prevista < h ? 'linha-alerta' : 'linha-pendente') : 'linha-ok')}
          colunas={[
            { titulo: 'Bovino', valor: (v) => <Link to={`/bovinos/${v.bovino_id}`}>{v.bovino_identificacao}</Link> },
            { titulo: 'Vacina', valor: (v) => v.vacina_nome },
            ...(pendente
              ? [
                  { titulo: 'Data prevista', valor: (v: Vacinacao) => data(v.data_prevista) },
                  {
                    titulo: 'Situação',
                    valor: (v: Vacinacao) =>
                      v.data_prevista && v.data_prevista < h ? <Selo tom="vermelho">Atrasada</Selo> : <Selo tom="amarelo">Pendente</Selo>,
                  },
                ]
              : [
                  { titulo: 'Aplicada em', valor: (v: Vacinacao) => data(v.data_aplicacao) },
                  { titulo: 'Dose', valor: (v: Vacinacao) => `${v.numero_dose ? `${v.numero_dose}ª` : ''} ${v.dose ?? ''}`.trim() || '—' },
                  { titulo: 'Lote', valor: (v: Vacinacao) => v.lote_produto ?? '—' },
                  { titulo: 'Próxima dose', valor: (v: Vacinacao) => data(v.proxima_dose_em) },
                  { titulo: 'Situação', valor: () => <Selo tom="verde">Vacinado</Selo> },
                ]),
          ]}
          acoes={(v) => (
            <>
              {pendente && pode('vacinacoes.aplicar') && (
                <button type="button" className="action-button" onClick={() => setAplicar(v)}>
                  Aplicar
                </button>
              )}
              {pendente && pode('vacinacoes.cancelar') && (
                <button type="button" className="action-button" onClick={() => setCancelar(v)}>
                  Cancelar
                </button>
              )}
              {!pendente && pode('vacinacoes.anular') && (
                <button type="button" className="action-button" onClick={() => setAnular(v)}>
                  Anular
                </button>
              )}
            </>
          )}
        />
      )}
      {pag.controle}

      <DialogoMotivo
        titulo={`Aplicar ${aplicar?.vacina_nome ?? ''} em ${aplicar?.bovino_identificacao ?? ''}`}
        aberto={aplicar !== null}
        aoFechar={() => setAplicar(null)}
        semMotivo
        botao="Registrar aplicação"
        campos={
          <>
            <Campo nome="data_aplicacao" rotulo="Data de aplicação" tipo="date" obrigatorio max={hoje()} valor={hoje()} />
            <Campo nome="dose" rotulo="Dose" maxLength={40} />
            <Campo nome="lote_produto" rotulo="Lote do produto" maxLength={60} />
          </>
        }
        aoConfirmar={async (d) => {
          await api.post(`/vacinacoes/${aplicar?.id}/aplicar`, d)
          setAviso('Aplicação registrada.')
          aoAlterar()
          return true
        }}
      />
      <DialogoMotivo
        titulo="Cancelar agendamento"
        aberto={cancelar !== null}
        aoFechar={() => setCancelar(null)}
        botao="Cancelar agendamento"
        aoConfirmar={async (d) => {
          await api.post(`/vacinacoes/${cancelar?.id}/cancelar`, d)
          setAviso('Agendamento cancelado.')
          aoAlterar()
          return true
        }}
      />
      <DialogoMotivo
        titulo="Anular aplicação"
        aberto={anular !== null}
        aoFechar={() => setAnular(null)}
        botao="Anular"
        descricao={<p>Use para aplicações lançadas por engano. O registro permanece no histórico como anulado.</p>}
        aoConfirmar={async (d) => {
          await api.post(`/vacinacoes/${anular?.id}/anular`, d)
          setAviso('Aplicação anulada.')
          aoAlterar()
          return true
        }}
      />
    </Painel>
  )
}

function Reforcos() {
  const ind = useDados(() => api.get<Indicadores>('/painel/indicadores'), [])
  const lista = ind.dados?.vacinacao?.reforcos_a_vencer ?? []
  const h = hoje()
  return (
    <Painel titulo="Reforços vencidos e a vencer (30 dias)">
      <Mensagens erro={ind.erro} />
      {ind.carregando && !ind.dados && <Carregando />}
      {ind.dados && lista.length === 0 && <Vazio>Nenhum reforço vencido ou previsto para os próximos 30 dias.</Vazio>}
      {lista.length > 0 && (
        <Tabela
          itens={lista.map((r) => ({ ...r, id: `${r.bovino_id}-${r.tipo_vacina_id}` }))}
          linhaClasse={(r) => (r.proxima_dose_em < h ? 'linha-alerta' : 'linha-pendente')}
          colunas={[
            { titulo: 'Bovino', valor: (r) => <Link to={`/bovinos/${r.bovino_id}`}>{r.bovino_identificacao}</Link> },
            { titulo: 'Vacina', valor: (r) => r.vacina_nome },
            { titulo: 'Última aplicação', valor: (r) => data(r.ultima_aplicacao) },
            { titulo: 'Reforço em', valor: (r) => data(r.proxima_dose_em) },
            {
              titulo: 'Situação',
              valor: (r) => (r.proxima_dose_em < h ? <Selo tom="vermelho">Vencido</Selo> : <Selo tom="amarelo">A vencer</Selo>),
            },
          ]}
        />
      )}
    </Painel>
  )
}
