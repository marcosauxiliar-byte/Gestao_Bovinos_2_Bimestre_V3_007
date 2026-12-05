// Central de notificações: filtros por prioridade, leitura e situação; marcar lida(s); link ao módulo.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, consulta } from '../api/cliente'
import type { Notificacao, Prioridade } from '../api/tipos'
import { EVENTO_NOTIFICACOES } from '../componentes/Layout'
import { Cabecalho, Carregando, Mensagens, Painel, Selo, Vazio, useAcao, useDados } from '../componentes/ui'
import { dataHora, ROTULO_PRIORIDADE } from '../util/formato'

interface RespostaLista {
  itens: Notificacao[]
  total: number
  nao_lidas: number
  por_prioridade: Record<Prioridade, number>
}

const TOM = { ALTA: 'vermelho', MEDIA: 'amarelo', INFORMATIVA: 'azul' } as const

export default function Notificacoes() {
  const [prioridade, setPrioridade] = useState('')
  const [leitura, setLeitura] = useState('todas')
  const [situacao, setSituacao] = useState('abertas')
  const [versao, setVersao] = useState(0)
  const lista = useDados(
    () => api.get<RespostaLista>('/notificacoes' + consulta({ prioridade, leitura, situacao })),
    [prioridade, leitura, situacao, versao],
  )
  const acao = useAcao()
  const alterou = () => {
    setVersao((v) => v + 1)
    window.dispatchEvent(new Event(EVENTO_NOTIFICACOES))
  }
  const d = lista.dados

  return (
    <>
      <Cabecalho
        titulo="Central de notificações"
        descricao="Alertas gerados a partir dos dados reais da propriedade. Marcar como lida não resolve a pendência: ela some quando a situação for corrigida."
      >
        <button
          type="button"
          className="secondary-button"
          disabled={acao.ocupado || !d?.nao_lidas}
          onClick={async () => {
            if (await acao.executar(() => api.post('/notificacoes/ler-todas', {}))) alterou()
          }}
        >
          Marcar todas como lidas
        </button>
      </Cabecalho>

      <Painel>
        <div className="filters">
          <select aria-label="Prioridade" value={prioridade} onChange={(e) => setPrioridade(e.target.value)}>
            <option value="">Todas as prioridades</option>
            {(['ALTA', 'MEDIA', 'INFORMATIVA'] as const).map((p) => (
              <option key={p} value={p}>
                {ROTULO_PRIORIDADE[p]}
                {d?.por_prioridade ? ` (${d.por_prioridade[p]} não lida(s))` : ''}
              </option>
            ))}
          </select>
          <select aria-label="Leitura" value={leitura} onChange={(e) => setLeitura(e.target.value)}>
            <option value="todas">Lidas e não lidas</option>
            <option value="nao_lidas">Somente não lidas</option>
            <option value="lidas">Somente lidas</option>
          </select>
          <select aria-label="Situação" value={situacao} onChange={(e) => setSituacao(e.target.value)}>
            <option value="abertas">Abertas</option>
            <option value="resolvidas">Resolvidas</option>
            <option value="todas">Todas</option>
          </select>
          {d && <span className="texto-secundario">{d.nao_lidas} não lida(s)</span>}
        </div>
        <Mensagens erro={lista.erro || acao.erro} />
        {lista.carregando && !d && <Carregando />}
        {d && d.itens.length === 0 && <Vazio>Nenhuma notificação com esses filtros.</Vazio>}
        {d && d.itens.length > 0 && (
          <ul className="lista-notificacoes">
            {d.itens.map((n) => (
              <li
                key={n.id}
                className={`notificacao prioridade-${n.prioridade.toLowerCase()}${n.lida ? ' lida' : ''}${n.resolvida ? ' resolvida' : ''}`}
              >
                <div className="notificacao-topo">
                  <Selo tom={TOM[n.prioridade]}>{ROTULO_PRIORIDADE[n.prioridade]}</Selo>
                  {n.natureza === 'PENDENCIA' && (n.resolvida ? <Selo tom="verde">Resolvida</Selo> : <Selo tom="cinza">Pendência</Selo>)}
                  {!n.lida && <span className="ponto-nao-lida" aria-label="Não lida" />}
                  <time>{dataHora(n.atualizada_em)}</time>
                </div>
                <strong className="notificacao-titulo">{n.titulo}</strong>
                <p>{n.mensagem}</p>
                <div className="acoes-linha">
                  <Link
                    className="action-button"
                    to={n.link}
                    onClick={() => {
                      if (!n.lida) void api.post(`/notificacoes/${n.id}/ler`, {}).then(() => window.dispatchEvent(new Event(EVENTO_NOTIFICACOES)))
                    }}
                  >
                    Abrir
                  </Link>
                  {!n.lida && (
                    <button
                      type="button"
                      className="action-button"
                      onClick={async () => {
                        if (await acao.executar(() => api.post(`/notificacoes/${n.id}/ler`, {}))) alterou()
                      }}
                    >
                      Marcar como lida
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Painel>
    </>
  )
}
