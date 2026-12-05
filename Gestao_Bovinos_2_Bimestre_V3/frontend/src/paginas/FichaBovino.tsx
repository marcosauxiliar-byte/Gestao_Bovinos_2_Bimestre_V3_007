// Ficha individual do bovino: dados, edição, baixa (venda/morte), inativação, retificação e históricos.
import { useState } from 'react'
import type { ReactNode } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Bovino, EventoHistorico, Lista, Manejo, Movimentacao, Vacinacao } from '../api/tipos'
import { FormManejo } from '../componentes/FormManejo'
import {
  Abas,
  Cabecalho,
  Campo,
  Carregando,
  DialogoMotivo,
  Formulario,
  Mensagens,
  Painel,
  Selo,
  Tabela,
  Vazio,
  useAcao,
  useDados,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import {
  comNumeros,
  dadosDoFormulario,
  data,
  dataHora,
  hoje,
  idade,
  peso,
  ROTULO_ALOCACAO,
  ROTULO_CONDICAO,
  ROTULO_MOVIMENTACAO,
  ROTULO_VACINACAO,
  rotuloEvento,
} from '../util/formato'
import { CamposBovino, situacaoBovino, validarNascimento } from './Bovinos'

type Aba = 'movimentacoes' | 'vacinacoes' | 'manejos' | 'ocorrencias'
type Dialogo = '' | 'venda' | 'morte' | 'inativar' | 'retificar'

export default function FichaBovino() {
  const { id = '' } = useParams()
  const local = useLocation()
  const { pode, gerente } = useSessao()
  const bov = useDados(() => api.get<Bovino>(`/bovinos/${encodeURIComponent(id)}`), [id])
  const [aba, setAba] = useState<Aba>('ocorrencias')
  const [editando, setEditando] = useState(false)
  const [dialogo, setDialogo] = useState<Dialogo>('')
  const [versao, setVersao] = useState(0)
  const [aviso, setAviso] = useState((local.state as { criado?: boolean } | null)?.criado ? 'Bovino cadastrado com sucesso. Ele está pendente de alocação.' : '')
  const acao = useAcao()
  const b = bov.dados

  const atualizar = async (msg?: string) => {
    await bov.recarregar()
    setVersao((v) => v + 1)
    if (msg) setAviso(msg)
  }

  if (bov.carregando && !b) return <Carregando />
  if (!b)
    return (
      <>
        <Cabecalho titulo="Ficha do bovino" />
        <Mensagens erro={bov.erro || 'Bovino não encontrado.'} />
        <Link to="/bovinos" className="secondary-button">
          Voltar para a pesquisa
        </Link>
      </>
    )

  const vivoAtivo = b.ativo && b.condicao === 'VIVO'
  const s = situacaoBovino(b)

  return (
    <>
      <Cabecalho titulo={`Bovino ${b.identificacao}`} descricao="Ficha individual e histórico completo do animal.">
        <Link to="/bovinos" className="secondary-button">
          Voltar
        </Link>
      </Cabecalho>
      <Mensagens sucesso={aviso} erro={acao.erro} />

      <Painel
        titulo={
          <>
            Dados do animal <Selo tom={s.tom}>{s.texto}</Selo>
          </>
        }
        acoes={
          <>
            {vivoAtivo && pode('bovinos.editar') && !editando && (
              <button type="button" className="secondary-button" onClick={() => setEditando(true)}>
                Editar
              </button>
            )}
            {vivoAtivo && b.situacao_alocacao === 'PENDENTE' && pode('movimentacoes.registrar') && (
              <Link className="primary-button" to={`/movimentacoes?bovino=${b.id}`}>
                Alocar em pasto
              </Link>
            )}
            {vivoAtivo && pode('bovinos.venda') && (
              <button type="button" className="secondary-button" onClick={() => setDialogo('venda')}>
                Registrar venda
              </button>
            )}
            {vivoAtivo && pode('bovinos.morte') && (
              <button type="button" className="secondary-button perigo" onClick={() => setDialogo('morte')}>
                Registrar morte
              </button>
            )}
            {b.ativo && pode('bovinos.inativar') && (
              <button type="button" className="secondary-button" onClick={() => setDialogo('inativar')}>
                Inativar cadastro
              </button>
            )}
            {!b.ativo && pode('bovinos.reativar') && (
              <button
                type="button"
                className="secondary-button"
                disabled={acao.ocupado}
                onClick={async () => {
                  if (await acao.executar(() => api.post(`/bovinos/${b.id}/reativar`, {}))) void atualizar('Cadastro reativado.')
                }}
              >
                Reativar cadastro
              </button>
            )}
            {gerente && (
              <button type="button" className="secondary-button" onClick={() => setDialogo('retificar')}>
                Retificar
              </button>
            )}
          </>
        }
      >
        {editando ? (
          <EdicaoBovino
            bovino={b}
            aoCancelar={() => setEditando(false)}
            aoSalvar={() => {
              setEditando(false)
              void atualizar('Dados atualizados.')
            }}
          />
        ) : (
          <dl className="ficha">
            <Item rotulo="Identificação" valor={b.identificacao} />
            <Item rotulo="Marca" valor={b.marca} />
            <Item rotulo="Sexo" valor={b.sexo} />
            <Item rotulo="Raça" valor={b.raca} />
            <Item rotulo="Nascimento" valor={`${data(b.data_nascimento)} (${idade(b.data_nascimento)})`} />
            <Item rotulo="Peso" valor={peso(b.peso_kg)} />
            <Item rotulo="Condição" valor={ROTULO_CONDICAO[b.condicao]} />
            <Item
              rotulo="Pasto atual"
              valor={b.pasto_nome ?? <Selo tom={b.situacao_alocacao === 'PENDENTE' ? 'amarelo' : 'cinza'}>{ROTULO_ALOCACAO[b.situacao_alocacao]}</Selo>}
            />
            {b.data_baixa && <Item rotulo={b.condicao === 'MORTO' ? 'Data da morte' : 'Data da venda'} valor={data(b.data_baixa)} />}
            {b.motivo_baixa && <Item rotulo="Motivo da baixa" valor={b.motivo_baixa} />}
            {!b.ativo && <Item rotulo="Inativado em" valor={dataHora(b.inativado_em)} />}
            {!b.ativo && <Item rotulo="Motivo da inativação" valor={b.motivo_inativacao} />}
            <Item rotulo="Cadastrado em" valor={dataHora(b.criado_em)} />
            {b.fonte !== 'SISTEMA' && <Item rotulo="Origem" valor="Migrado da V3" />}
          </dl>
        )}
        {b.retificacoes && b.retificacoes.length > 0 && (
          <details className="retificacoes">
            <summary>Retificações autorizadas ({b.retificacoes.length})</summary>
            <ul>
              {b.retificacoes.map((r) => (
                <li key={r.id}>
                  {dataHora(r.criado_em)} — {r.campo}: “{r.valor_anterior}” → “{r.valor_novo}”. Motivo: {r.motivo}
                </li>
              ))}
            </ul>
          </details>
        )}
      </Painel>

      <Painel>
        <Abas<Aba>
          ativa={aba}
          aoMudar={setAba}
          abas={[
            { id: 'ocorrencias', rotulo: 'Ocorrências' },
            ...(pode('movimentacoes.consultar') ? [{ id: 'movimentacoes' as Aba, rotulo: 'Movimentações' }] : []),
            ...(pode('vacinacoes.consultar') ? [{ id: 'vacinacoes' as Aba, rotulo: 'Vacinações' }] : []),
            ...(pode('manejos.consultar') || pode('manejos.registrar')
              ? [{ id: 'manejos' as Aba, rotulo: 'Manejo e medicamentos' }]
              : []),
          ]}
        />
        {aba === 'ocorrencias' && <Ocorrencias bovinoId={b.id} versao={versao} />}
        {aba === 'movimentacoes' && <HistMovimentacoes bovinoId={b.id} versao={versao} />}
        {aba === 'vacinacoes' && <HistVacinacoes bovinoId={b.id} versao={versao} />}
        {aba === 'manejos' && (
          <HistManejos bovinoId={b.id} versao={versao} podeRegistrar={vivoAtivo && pode('manejos.registrar')} aoSalvar={() => setVersao((v) => v + 1)} />
        )}
      </Painel>

      <DialogoMotivo
        titulo={dialogo === 'venda' ? 'Registrar venda' : 'Registrar morte'}
        aberto={dialogo === 'venda' || dialogo === 'morte'}
        aoFechar={() => setDialogo('')}
        botao={dialogo === 'venda' ? 'Confirmar venda' : 'Confirmar morte'}
        descricao={
          <p>
            O bovino <strong>{b.identificacao}</strong> sairá do pasto e do rebanho ativo. A operação fica registrada no
            histórico e só pode ser desfeita por retificação autorizada pelo gerente.
          </p>
        }
        campos={<Campo nome="data_baixa" rotulo="Data" tipo="date" obrigatorio max={hoje()} valor={hoje()} />}
        aoConfirmar={async (d) => {
          await api.post(`/bovinos/${b.id}/baixa`, { ...d, condicao: dialogo === 'venda' ? 'VENDIDO' : 'MORTO' })
          void atualizar(dialogo === 'venda' ? 'Venda registrada.' : 'Morte registrada.')
          return true
        }}
      />
      <DialogoMotivo
        titulo="Inativar cadastro"
        aberto={dialogo === 'inativar'}
        aoFechar={() => setDialogo('')}
        botao="Inativar"
        descricao={
          <p>
            Use apenas para cadastros lançados por engano ou em duplicidade. Nada é excluído: o cadastro pode ser reativado.
            Para venda ou morte use os botões específicos.
          </p>
        }
        aoConfirmar={async (d) => {
          await api.post(`/bovinos/${b.id}/inativar`, d)
          void atualizar('Cadastro inativado.')
          return true
        }}
      />
      <DialogoMotivo
        titulo="Retificação autorizada"
        aberto={dialogo === 'retificar'}
        aoFechar={() => setDialogo('')}
        botao="Retificar"
        minimo={10}
        descricao={<p>Correção excepcional, registrada em auditoria com valor anterior, valor novo e motivo.</p>}
        campos={
          <>
            <Campo
              nome="campo"
              rotulo="Campo"
              obrigatorio
              opcoes={[
                { valor: 'identificacao', rotulo: 'Identificação' },
                ...(b.condicao !== 'VIVO' ? [{ valor: 'condicao', rotulo: 'Condição (desfazer venda/morte)' }] : []),
              ]}
            />
            <Campo nome="valor_novo" rotulo="Valor novo" obrigatorio maxLength={40} ajuda="Para condição use VIVO, VENDIDO ou MORTO." />
          </>
        }
        aoConfirmar={async (d) => {
          await api.post(`/bovinos/${b.id}/retificacoes`, d)
          void atualizar('Retificação registrada.')
          return true
        }}
      />
    </>
  )
}

function Item({ rotulo, valor }: { rotulo: string; valor: ReactNode }) {
  return (
    <div>
      <dt>{rotulo}</dt>
      <dd>{valor === null || valor === undefined || valor === '' ? '—' : valor}</dd>
    </div>
  )
}

function EdicaoBovino({ bovino, aoCancelar, aoSalvar }: { bovino: Bovino; aoCancelar: () => void; aoSalvar: () => void }) {
  const acao = useAcao()
  return (
    <Formulario
      botao="Salvar alterações"
      ocupado={acao.ocupado}
      erro={acao.erro}
      extras={
        <button type="button" className="secondary-button" onClick={aoCancelar}>
          Cancelar
        </button>
      }
      aoEnviar={async (form) => {
        const d = dadosDoFormulario(form)
        const invalido = validarNascimento(d)
        if (invalido) return acao.setErro(invalido)
        if (await acao.executar(() => api.patch(`/bovinos/${bovino.id}`, comNumeros(d, ['peso_kg'])))) aoSalvar()
      }}
    >
      <CamposBovino bovino={bovino} comIdentificacao={false} />
      <p className="nota form-group-wide">
        A identificação só pode ser corrigida por retificação do gerente; o pasto é alterado em Movimentação de pastos.
      </p>
    </Formulario>
  )
}

function Ocorrencias({ bovinoId, versao }: { bovinoId: string; versao: number }) {
  const h = useDados(() => api.get<Lista<EventoHistorico>>(`/bovinos/${bovinoId}/historico`).then((r) => r.itens), [bovinoId, versao])
  if (h.carregando && !h.dados) return <Carregando />
  if (h.erro) return <Mensagens erro={h.erro} />
  if (!h.dados?.length) return <Vazio>Nenhuma ocorrência registrada.</Vazio>
  return (
    <ul className="linha-tempo">
      {h.dados.map((e) => (
        <li key={e.id}>
          <time>{dataHora(e.ocorrido_em)}</time>
          <span>
            <strong>{rotuloEvento(e.tipo_evento)}</strong> — {e.descricao}
            {e.responsavel_email && <small className="texto-secundario"> · {e.responsavel_email}</small>}
          </span>
        </li>
      ))}
    </ul>
  )
}

function HistMovimentacoes({ bovinoId, versao }: { bovinoId: string; versao: number }) {
  const m = useDados(() => api.get<Lista<Movimentacao>>(`/movimentacoes?bovino_id=${bovinoId}`).then((r) => r.itens), [bovinoId, versao])
  if (m.carregando && !m.dados) return <Carregando />
  return (
    <>
      <Mensagens erro={m.erro} />
      <Tabela
        itens={m.dados ?? []}
        vazio="Nenhuma movimentação registrada."
        colunas={[
          { titulo: 'Data', valor: (x) => data(x.data_movimentacao ?? x.ocorrido_em) },
          { titulo: 'Tipo', valor: (x) => ROTULO_MOVIMENTACAO[x.tipo] ?? x.tipo },
          { titulo: 'Origem', valor: (x) => x.pasto_origem_nome ?? '—' },
          { titulo: 'Destino', valor: (x) => x.pasto_destino_nome ?? '—' },
          { titulo: 'Motivo', valor: (x) => x.motivo ?? '—' },
          { titulo: 'Responsável', valor: (x) => x.responsavel_email ?? '—' },
        ]}
      />
    </>
  )
}

function HistVacinacoes({ bovinoId, versao }: { bovinoId: string; versao: number }) {
  const v = useDados(() => api.get<Lista<Vacinacao>>(`/vacinacoes?bovino_id=${bovinoId}`).then((r) => r.itens), [bovinoId, versao])
  if (v.carregando && !v.dados) return <Carregando />
  return (
    <>
      <Mensagens erro={v.erro} />
      <Tabela
        itens={v.dados ?? []}
        vazio="Nenhuma vacinação registrada."
        colunas={[
          { titulo: 'Vacina', valor: (x) => x.vacina_nome },
          { titulo: 'Situação', valor: (x) => <Selo tom={x.status === 'APLICADA' ? 'verde' : x.status === 'PENDENTE' ? 'amarelo' : 'cinza'}>{ROTULO_VACINACAO[x.status]}</Selo> },
          { titulo: 'Prevista', valor: (x) => data(x.data_prevista) },
          { titulo: 'Aplicada em', valor: (x) => data(x.data_aplicacao) },
          { titulo: 'Dose', valor: (x) => (x.numero_dose ? `${x.numero_dose}ª` : '—') },
          { titulo: 'Próxima dose', valor: (x) => data(x.proxima_dose_em) },
        ]}
      />
    </>
  )
}

function HistManejos({
  bovinoId,
  versao,
  podeRegistrar,
  aoSalvar,
}: {
  bovinoId: string
  versao: number
  podeRegistrar: boolean
  aoSalvar: () => void
}) {
  const { pode } = useSessao()
  const m = useDados(
    pode('manejos.consultar') ? () => api.get<Lista<Manejo>>(`/manejos?bovino_id=${bovinoId}`).then((r) => r.itens) : null,
    [bovinoId, versao],
  )
  return (
    <>
      {podeRegistrar && (
        <details className="bloco-form">
          <summary>Registrar manejo, medicamento ou vermifugação</summary>
          <FormManejo bovinoId={bovinoId} aoSalvar={aoSalvar} />
        </details>
      )}
      <Mensagens erro={m.erro} />
      {pode('manejos.consultar') && (
        <Tabela
          itens={m.dados ?? []}
          vazio="Nenhum manejo registrado."
          linhaClasse={(x) => (x.status === 'ANULADO' ? 'linha-anulada' : '')}
          colunas={[
            { titulo: 'Data', valor: (x) => data(x.data_manejo) },
            { titulo: 'Categoria', valor: (x) => x.categoria },
            { titulo: 'Descrição', valor: (x) => x.descricao },
            {
              titulo: 'Produto',
              valor: (x) => (x.medicamento_nome ? `${x.medicamento_nome}${x.dose ? ` · ${x.dose} ${x.unidade_dose ?? ''}` : ''}` : '—'),
            },
            { titulo: 'Situação', valor: (x) => (x.status === 'ANULADO' ? <Selo tom="cinza">Anulado</Selo> : <Selo tom="verde">Registrado</Selo>) },
            { titulo: 'Responsável', valor: (x) => x.responsavel_email ?? '—' },
          ]}
        />
      )}
    </>
  )
}
