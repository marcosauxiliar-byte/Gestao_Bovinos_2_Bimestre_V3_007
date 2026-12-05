// Histórico de eventos da propriedade (somente leitura).
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/cliente'
import type { EventoHistorico, Lista } from '../api/tipos'
import { Cabecalho, Carregando, Mensagens, Painel, Tabela, useDados, usePaginaLocal } from '../componentes/ui'
import { dataHora, rotuloEvento } from '../util/formato'

export default function Historico() {
  const lista = useDados(() => api.get<Lista<EventoHistorico>>('/historico?limite=2000').then((r) => r.itens), [])
  const [filtro, setFiltro] = useState('')
  const [tipo, setTipo] = useState('')
  const todos = lista.dados ?? []
  const tipos = [...new Set(todos.map((e) => e.tipo_evento))].sort()
  const itens = todos.filter(
    (e) =>
      (!tipo || e.tipo_evento === tipo) &&
      (!filtro || `${e.bovino_identificacao ?? ''} ${e.descricao} ${e.responsavel_email ?? ''}`.toLowerCase().includes(filtro.toLowerCase())),
  )
  const pag = usePaginaLocal(itens, 30)

  return (
    <>
      <Cabecalho titulo="Histórico" descricao="Eventos registrados na propriedade, do mais recente para o mais antigo." />
      <Painel>
        <div className="filters">
          <input
            className="search-input"
            aria-label="Filtrar histórico"
            placeholder="Filtrar por bovino, descrição ou responsável"
            value={filtro}
            onChange={(e) => {
              setFiltro(e.target.value)
              pag.irPara(1)
            }}
          />
          <select
            aria-label="Tipo de evento"
            value={tipo}
            onChange={(e) => {
              setTipo(e.target.value)
              pag.irPara(1)
            }}
          >
            <option value="">Todos os eventos</option>
            {tipos.map((t) => (
              <option key={t} value={t}>
                {rotuloEvento(t)}
              </option>
            ))}
          </select>
        </div>
        <Mensagens erro={lista.erro} />
        {lista.carregando && !lista.dados ? (
          <Carregando />
        ) : (
          <Tabela
            itens={pag.visiveis}
            vazio="Nenhum evento encontrado."
            colunas={[
              { titulo: 'Data e hora', valor: (e) => dataHora(e.ocorrido_em) },
              { titulo: 'Evento', valor: (e) => rotuloEvento(e.tipo_evento) },
              {
                titulo: 'Bovino',
                valor: (e) => (e.bovino_id ? <Link to={`/bovinos/${e.bovino_id}`}>{e.bovino_identificacao}</Link> : '—'),
              },
              { titulo: 'Descrição', valor: (e) => e.descricao },
              { titulo: 'Registrado por', valor: (e) => e.responsavel_email ?? '—' },
            ]}
          />
        )}
        {pag.controle}
      </Painel>
    </>
  )
}
