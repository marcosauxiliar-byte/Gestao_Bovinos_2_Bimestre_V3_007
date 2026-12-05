// Painel de controle: indicadores reais, ocupação dos pastos, ações rápidas, atividade recente e notificações.
import { Link } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Indicadores, Lista, Notificacao } from '../api/tipos'
import {
  BarraOcupacao,
  Cabecalho,
  Carregando,
  CartaoIndicador,
  Mensagens,
  Painel as Secao,
  Selo,
  Vazio,
  useDados,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { data, dataHora, numero, rotuloEvento, ROTULO_PRIORIDADE } from '../util/formato'

const TOM_PRIORIDADE = { ALTA: 'vermelho', MEDIA: 'amarelo', INFORMATIVA: 'azul' } as const

export default function Painel() {
  const { pode, sessao, gerente } = useSessao()
  const ind = useDados(() => api.get<Indicadores>('/painel/indicadores'), [])
  const notif = useDados(
    pode('notificacoes.consultar')
      ? () => api.get<Lista<Notificacao>>('/notificacoes?leitura=nao_lidas')
      : null,
    [],
  )
  const d = ind.dados
  const def = d?.definicoes ?? {}

  const acoes = [
    { para: '/bovinos/novo', rotulo: '+ Cadastrar bovino', perm: 'bovinos.cadastrar' },
    { para: '/movimentacoes', rotulo: '🔀 Movimentar bovinos', perm: 'movimentacoes.registrar' },
    { para: '/vacinacoes', rotulo: '💉 Registrar vacinação', perm: 'vacinacoes.aplicar' },
    { para: '/manejo', rotulo: '🩺 Registrar manejo', perm: 'manejos.registrar' },
    { para: '/atividades', rotulo: '✅ Distribuir atividade', perm: 'atividades.cadastrar' },
  ].filter((a) => pode(a.perm))

  return (
    <>
      <Cabecalho
        titulo="Painel de controle"
        descricao={`Situação atual de ${sessao?.fazenda.nome ?? 'sua propriedade'}${d ? ` em ${data(d.data_referencia)}` : ''}.`}
      >
        <button type="button" className="secondary-button" onClick={() => void ind.recarregar()}>
          Atualizar
        </button>
      </Cabecalho>
      <Mensagens erro={ind.erro} />
      {ind.carregando && !d && <Carregando />}

      {acoes.length > 0 && (
        <div className="acoes-rapidas" aria-label="Ações rápidas">
          {acoes.map((a) => (
            <Link key={a.para + a.rotulo} to={a.para} className="secondary-button">
              {a.rotulo}
            </Link>
          ))}
        </div>
      )}

      {d?.rebanho && (
        <Secao titulo="Rebanho">
          <div className="cards">
            <CartaoIndicador rotulo="Total cadastrados" valor={d.rebanho.total_cadastrados} para="/bovinos?grupo=todos" dica={def.total_cadastrados} />
            <CartaoIndicador rotulo="Ativos (rebanho atual)" valor={d.rebanho.ativos} para="/bovinos?grupo=rebanho" dica={def.ativos} tom="verde" />
            <CartaoIndicador rotulo="Machos" valor={d.rebanho.machos} para="/bovinos?grupo=rebanho&sexo=Macho" dica={def.machos} />
            <CartaoIndicador rotulo="Fêmeas" valor={d.rebanho.femeas} para="/bovinos?grupo=rebanho&sexo=Fêmea" dica={def.femeas} />
            <CartaoIndicador rotulo="Alocados" valor={d.rebanho.alocados} para="/bovinos?grupo=rebanho&situacao_alocacao=ALOCADO" dica={def.alocados} />
            <CartaoIndicador
              rotulo="Pendentes de alocação"
              valor={d.rebanho.pendentes_alocacao}
              para="/bovinos?grupo=rebanho&situacao_alocacao=PENDENTE"
              dica={def.pendentes_alocacao}
              tom={d.rebanho.pendentes_alocacao ? 'amarelo' : undefined}
            />
            <CartaoIndicador rotulo="Vendidos" valor={d.rebanho.vendidos} para="/bovinos?grupo=vendidos" dica={def.vendidos} />
            <CartaoIndicador rotulo="Mortos" valor={d.rebanho.mortos} para="/bovinos?grupo=mortos" dica={def.mortos} />
            <CartaoIndicador rotulo="Inativos" valor={d.rebanho.inativos} para="/bovinos?grupo=inativos" dica={def.inativos} tom="cinza" />
            <CartaoIndicador rotulo="Peso médio" valor={d.rebanho.peso_medio_kg === null ? '—' : `${numero(d.rebanho.peso_medio_kg)} kg`} dica={def.peso_medio_kg} />
          </div>
        </Secao>
      )}

      <div className="dashboard-grid">
        {d?.vacinacao && (
          <Secao titulo="Vacinações">
            <div className="cards cards-compactos">
              <CartaoIndicador rotulo="Pendentes" valor={d.vacinacao.pendentes} para="/vacinacoes?aba=agendadas" dica={def.vacinacoes_pendentes} tom="amarelo" />
              <CartaoIndicador
                rotulo="Atrasadas"
                valor={d.vacinacao.atrasadas}
                para="/vacinacoes?aba=agendadas&atrasadas=1"
                dica={def.vacinacoes_atrasadas}
                tom={d.vacinacao.atrasadas ? 'vermelho' : undefined}
              />
              <CartaoIndicador rotulo="Próximos 7 dias" valor={d.vacinacao.proximos_7_dias} para="/vacinacoes?aba=agendadas" />
              <CartaoIndicador rotulo="Aplicadas" valor={d.vacinacao.aplicadas} para="/vacinacoes?aba=aplicadas" dica={def.vacinacoes_aplicadas} tom="verde" />
              <CartaoIndicador
                rotulo="Reforços vencidos"
                valor={d.vacinacao.reforcos_vencidos}
                para="/vacinacoes?aba=reforcos"
                tom={d.vacinacao.reforcos_vencidos ? 'vermelho' : undefined}
              />
            </div>
          </Secao>
        )}

        {(d?.atividades || d?.equipe) && (
          <Secao titulo="Equipe e atividades">
            <div className="cards cards-compactos">
              {d.equipe && <CartaoIndicador rotulo="Funcionários ativos" valor={d.equipe.funcionarios_ativos} para={gerente ? '/funcionarios' : undefined} dica={def.funcionarios_ativos} />}
              {d.equipe && <CartaoIndicador rotulo="Com acesso ao sistema" valor={d.equipe.com_acesso} para={gerente ? '/funcionarios' : undefined} />}
              {d.atividades && (
                <CartaoIndicador
                  rotulo={d.atividades.escopo === 'proprias' ? 'Minhas atividades pendentes' : 'Atividades pendentes'}
                  valor={d.atividades.pendentes}
                  para="/atividades"
                  dica={def.atividades_pendentes}
                  tom="amarelo"
                />
              )}
              {d.atividades && (
                <CartaoIndicador
                  rotulo="Atividades atrasadas"
                  valor={d.atividades.atrasadas}
                  para="/atividades"
                  tom={d.atividades.atrasadas ? 'vermelho' : undefined}
                />
              )}
            </div>
          </Secao>
        )}
      </div>

      {d?.pastos && (
        <Secao
          titulo="Ocupação dos pastos"
          acoes={
            <span className="texto-secundario">
              {d.pastos.total} pasto(s) · {d.pastos.disponiveis} com vagas · {d.pastos.lotados} lotado(s) · ocupação geral{' '}
              {numero(d.pastos.taxa_ocupacao)}%
            </span>
          }
        >
          <div className="cards cards-compactos">
            <CartaoIndicador rotulo="Pastos ativos" valor={d.pastos.total} para="/pastos" dica={def.pastos_total} />
            <CartaoIndicador rotulo="Disponíveis" valor={d.pastos.disponiveis} para="/pastos" dica={def.pastos_disponiveis} tom="verde" />
            <CartaoIndicador
              rotulo="Lotados"
              valor={d.pastos.lotados}
              para="/pastos"
              dica={def.pastos_lotados}
              tom={d.pastos.lotados ? 'vermelho' : undefined}
            />
          </div>
          {d.pastos.lista.length === 0 ? (
            <Vazio>Nenhum pasto ativo cadastrado.</Vazio>
          ) : (
            <ul className="lista-ocupacao">
              {d.pastos.lista.map((p) => (
                <li key={p.id}>
                  <span className="lista-ocupacao-nome">{p.nome}</span>
                  <BarraOcupacao ocupacao={p.ocupacao} capacidade={p.capacidade} />
                </li>
              ))}
            </ul>
          )}
        </Secao>
      )}

      <div className="dashboard-grid">
        {notif.dados && (
          <Secao titulo="Notificações não lidas" acoes={<Link to="/notificacoes">Ver todas</Link>}>
            {notif.dados.itens.length === 0 ? (
              <Vazio>Nenhuma notificação pendente de leitura.</Vazio>
            ) : (
              <ul className="lista-notificacoes compacta">
                {notif.dados.itens.slice(0, 6).map((n) => (
                  <li key={n.id} className={`notificacao prioridade-${n.prioridade.toLowerCase()}`}>
                    <Selo tom={TOM_PRIORIDADE[n.prioridade]}>{ROTULO_PRIORIDADE[n.prioridade]}</Selo>
                    <Link to={n.link}>{n.titulo}</Link>
                  </li>
                ))}
              </ul>
            )}
          </Secao>
        )}
        {d?.atividades_recentes && (
          <Secao titulo="Atividade recente" acoes={pode('historico.consultar') && <Link to="/historico">Histórico completo</Link>}>
            {d.atividades_recentes.length === 0 ? (
              <Vazio>Nenhum evento registrado ainda.</Vazio>
            ) : (
              <ul className="linha-tempo">
                {d.atividades_recentes.map((e) => (
                  <li key={e.id}>
                    <time>{dataHora(e.ocorrido_em)}</time>
                    <span>
                      <strong>{rotuloEvento(e.tipo_evento)}</strong>
                      {e.bovino_identificacao && (
                        <>
                          {' '}
                          · <Link to={`/bovinos/${e.bovino_id}`}>{e.bovino_identificacao}</Link>
                        </>
                      )}{' '}
                      — {e.descricao}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </Secao>
        )}
      </div>
    </>
  )
}
