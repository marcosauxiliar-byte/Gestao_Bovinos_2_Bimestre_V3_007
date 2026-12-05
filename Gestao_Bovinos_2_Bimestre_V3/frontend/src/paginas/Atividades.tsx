// Atividades: distribuição para funcionários (com ou sem acesso), conclusão com executor e lançamento de atividade já realizada.
import { useState } from 'react'
import { api } from '../api/cliente'
import type { Atividade, Funcionario, Lista } from '../api/tipos'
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
  useAcao,
  useDados,
  usePaginaLocal,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { dadosDoFormulario, data, dataHora, hoje, ROTULO_ATIVIDADE } from '../util/formato'

type Status = 'PENDENTE' | 'CONCLUIDA' | 'CANCELADA'

export default function Atividades() {
  const { pode, sessao } = useSessao()
  const [status, setStatus] = useState<Status>('PENDENTE')
  const [versao, setVersao] = useState(0)
  const podeDistribuir = pode('atividades.cadastrar')
  const funcionarios = useDados(
    podeDistribuir ? () => api.get<Lista<Funcionario>>('/funcionarios?ativo=true').then((r) => r.itens) : null,
    [],
  )
  const lista = useDados(() => api.get<Lista<Atividade>>(`/atividades?status=${status}`).then((r) => r.itens), [status, versao])
  const pag = usePaginaLocal(lista.dados ?? [], 25)
  const [concluir, setConcluir] = useState<Atividade | null>(null)
  const [cancelar, setCancelar] = useState<Atividade | null>(null)
  const [aviso, setAviso] = useState('')
  const [modo, setModo] = useState<'distribuir' | 'realizada'>('distribuir')
  const [chave, setChave] = useState(0)
  const acao = useAcao()
  const h = hoje()
  const opcoesFunc = (funcionarios.dados ?? []).map((f) => ({
    valor: f.id,
    rotulo: `${f.nome} — ${f.funcao}${f.acesso_sistema ? '' : ' (sem acesso ao sistema)'}`,
  }))
  const atualizar = (msg: string) => {
    setAviso(msg)
    setVersao((v) => v + 1)
  }
  // Pode concluir: o próprio responsável (com acesso) ou quem distribui atividades.
  const podeConcluir = (a: Atividade) =>
    a.status === 'PENDENTE' &&
    (podeDistribuir || (pode('atividades.concluir') && a.responsavel_id === sessao?.usuario.funcionario_id))

  return (
    <>
      <Cabecalho
        titulo="Atividades"
        descricao={
          pode('atividades.consultar')
            ? 'Distribuição e acompanhamento das atividades da equipe.'
            : 'Atividades atribuídas a você.'
        }
      />
      <Mensagens sucesso={aviso} />

      {podeDistribuir && (
        <Painel titulo="Nova atividade">
          <div className="alternador" role="radiogroup" aria-label="Tipo de lançamento">
            <label>
              <input type="radio" checked={modo === 'distribuir'} onChange={() => setModo('distribuir')} /> Distribuir atividade
              (a fazer)
            </label>
            <label>
              <input type="radio" checked={modo === 'realizada'} onChange={() => setModo('realizada')} /> Lançar atividade já
              realizada
            </label>
          </div>
          {opcoesFunc.length === 0 && !funcionarios.carregando && (
            <Mensagens erro="Nenhum funcionário ativo. Cadastre a equipe em Funcionários." />
          )}
          <Formulario
            key={`${modo}-${chave}`}
            ocupado={acao.ocupado}
            erro={acao.erro}
            sucesso={acao.sucesso}
            botao={modo === 'distribuir' ? 'Distribuir' : 'Registrar como realizada'}
            aoEnviar={async (form) => {
              const d = dadosDoFormulario(form)
              const r = await acao.executar(
                () => api.post(modo === 'distribuir' ? '/atividades' : '/atividades/realizadas', d),
                modo === 'distribuir' ? 'Atividade distribuída.' : 'Atividade registrada como realizada.',
              )
              if (r) {
                setChave((c) => c + 1)
                setVersao((v) => v + 1)
              }
            }}
          >
            <Campo nome="descricao" rotulo="Descrição" obrigatorio largo maxLength={300} placeholder="Ex.: consertar a cerca do piquete 2" />
            {modo === 'distribuir' ? (
              <>
                <Campo nome="responsavel_id" rotulo="Responsável" obrigatorio opcoes={opcoesFunc} />
                <Campo nome="prazo" rotulo="Prazo" tipo="date" min={h} />
              </>
            ) : (
              <>
                <Campo nome="executado_por" rotulo="Executada por" obrigatorio opcoes={opcoesFunc} />
                <Campo nome="data_execucao" rotulo="Data de execução" tipo="date" obrigatorio max={h} valor={h} />
                <Campo nome="observacao_execucao" rotulo="Observação" multilinha largo maxLength={500} />
              </>
            )}
            <p className="nota form-group-wide">
              Funcionários sem acesso ao sistema também recebem atividades; a conclusão é registrada por quem tem acesso,
              informando quem executou.
            </p>
          </Formulario>
        </Painel>
      )}

      <Painel titulo="Atividades">
        <Abas<Status>
          ativa={status}
          aoMudar={(s) => {
            setStatus(s)
            pag.irPara(1)
          }}
          abas={[
            { id: 'PENDENTE', rotulo: 'Pendentes' },
            { id: 'CONCLUIDA', rotulo: 'Concluídas' },
            { id: 'CANCELADA', rotulo: 'Canceladas' },
          ]}
        />
        <Mensagens erro={lista.erro} />
        {lista.carregando && !lista.dados ? (
          <Carregando />
        ) : (
          <Tabela
            itens={pag.visiveis}
            vazio="Nenhuma atividade nesta situação."
            linhaClasse={(a) => (a.status === 'PENDENTE' && a.prazo && a.prazo < h ? 'linha-alerta' : '')}
            colunas={[
              { titulo: 'Atividade', valor: (a) => a.descricao },
              { titulo: 'Responsável', valor: (a) => a.responsavel_nome ?? '—' },
              {
                titulo: 'Prazo',
                valor: (a) => (
                  <>
                    {data(a.prazo)}
                    {a.status === 'PENDENTE' && a.prazo && a.prazo < h && (
                      <>
                        {' '}
                        <Selo tom="vermelho">Atrasada</Selo>
                      </>
                    )}
                  </>
                ),
              },
              ...(status === 'CONCLUIDA'
                ? [
                    { titulo: 'Executada por', valor: (a: Atividade) => a.executado_por_nome ?? '—' },
                    { titulo: 'Execução', valor: (a: Atividade) => data(a.data_execucao) },
                    { titulo: 'Registrada por', valor: (a: Atividade) => `${a.concluida_por_nome ?? '—'} · ${dataHora(a.concluida_em)}` },
                    { titulo: 'Observação', valor: (a: Atividade) => a.observacao_execucao ?? '—' },
                  ]
                : status === 'CANCELADA'
                  ? [{ titulo: 'Motivo', valor: (a: Atividade) => a.motivo_cancelamento ?? '—' }]
                  : [
                      { titulo: 'Criada por', valor: (a: Atividade) => a.criado_por_nome ?? '—' },
                      { titulo: 'Situação', valor: (a: Atividade) => <Selo tom="amarelo">{ROTULO_ATIVIDADE[a.status]}</Selo> },
                    ]),
            ]}
            acoes={(a) => (
              <>
                {podeConcluir(a) && (
                  <button type="button" className="action-button" onClick={() => setConcluir(a)}>
                    Concluir
                  </button>
                )}
                {a.status === 'PENDENTE' && pode('atividades.cancelar') && (
                  <button type="button" className="action-button" onClick={() => setCancelar(a)}>
                    Cancelar
                  </button>
                )}
              </>
            )}
          />
        )}
        {pag.controle}
      </Painel>

      <DialogoMotivo
        titulo="Concluir atividade"
        aberto={concluir !== null}
        aoFechar={() => setConcluir(null)}
        semMotivo
        botao="Concluir"
        descricao={<p>{concluir?.descricao}</p>}
        campos={
          <>
            {podeDistribuir && (
              <Campo
                nome="executado_por"
                rotulo="Executada por"
                opcoes={opcoesFunc}
                valor={concluir?.responsavel_id}
                ajuda="Por padrão, o responsável pela atividade."
              />
            )}
            <Campo nome="data_execucao" rotulo="Data de execução" tipo="date" max={h} valor={h} obrigatorio />
            <Campo nome="observacao_execucao" rotulo="Observação" multilinha largo maxLength={500} />
          </>
        }
        aoConfirmar={async (d) => {
          await api.post(`/atividades/${concluir?.id}/concluir`, d)
          atualizar('Atividade concluída.')
          return true
        }}
      />
      <DialogoMotivo
        titulo="Cancelar atividade"
        aberto={cancelar !== null}
        aoFechar={() => setCancelar(null)}
        botao="Cancelar atividade"
        aoConfirmar={async (d) => {
          await api.post(`/atividades/${cancelar?.id}/cancelar`, d)
          atualizar('Atividade cancelada.')
          return true
        }}
      />
    </>
  )
}
