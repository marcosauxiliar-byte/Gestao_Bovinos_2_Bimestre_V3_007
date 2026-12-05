// Pesquisa paginada de bovinos com seleção múltipla (movimentações, vacinação coletiva).
// Só lista após o usuário pesquisar ou aplicar um filtro — nunca carrega o rebanho inteiro.
import { useState } from 'react'
import { api, consulta } from '../api/cliente'
import type { Bovino, Pagina, Pasto } from '../api/tipos'
import { ROTULO_ALOCACAO } from '../util/formato'
import { Carregando, Mensagens, Paginacao, Vazio } from './ui'

export interface FiltroSeletor {
  situacao_alocacao?: string
  pasto_id?: string
}

const POR_PAGINA = 20

export function SeletorBovinos({
  selecionados,
  aoMudar,
  pastos = [],
  filtroFixo = {},
  permitirFiltroAlocacao = true,
}: {
  selecionados: Map<string, Bovino>
  aoMudar: (novos: Map<string, Bovino>) => void
  pastos?: Pasto[]
  filtroFixo?: FiltroSeletor
  permitirFiltroAlocacao?: boolean
}) {
  const [q, setQ] = useState('')
  const [alocacao, setAlocacao] = useState(filtroFixo.situacao_alocacao ?? '')
  const [pastoId, setPastoId] = useState(filtroFixo.pasto_id ?? '')
  const [resultado, setResultado] = useState<Pagina<Bovino> | null>(null)
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)

  async function pesquisar(pagina = 1) {
    setCarregando(true)
    setErro('')
    try {
      setResultado(
        await api.get<Pagina<Bovino>>(
          '/bovinos' +
            consulta({
              q,
              grupo: 'rebanho',
              situacao_alocacao: alocacao,
              pasto_id: pastoId,
              pagina,
              por_pagina: POR_PAGINA,
            }),
        ),
      )
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro na pesquisa')
    } finally {
      setCarregando(false)
    }
  }

  const itens = resultado?.itens ?? []
  const todosMarcados = itens.length > 0 && itens.every((b) => selecionados.has(b.id))

  function alternar(b: Bovino, marcar: boolean) {
    const novo = new Map(selecionados)
    if (marcar) novo.set(b.id, b)
    else novo.delete(b.id)
    aoMudar(novo)
  }

  function alternarPagina(marcar: boolean) {
    const novo = new Map(selecionados)
    for (const b of itens) {
      if (marcar) novo.set(b.id, b)
      else novo.delete(b.id)
    }
    aoMudar(novo)
  }

  return (
    <div className="seletor">
      <div className="filters">
        <input
          className="search-input"
          aria-label="Pesquisar bovinos por identificação, marca ou raça"
          placeholder="Identificação, marca ou raça"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault()
              void pesquisar()
            }
          }}
        />
        {permitirFiltroAlocacao && (
          <select aria-label="Situação de alocação" value={alocacao} onChange={(e) => setAlocacao(e.target.value)}>
            <option value="">Todas as situações</option>
            <option value="PENDENTE">Pendentes de alocação</option>
            <option value="ALOCADO">Alocados</option>
          </select>
        )}
        {pastos.length > 0 && (
          <select aria-label="Pasto atual" value={pastoId} onChange={(e) => setPastoId(e.target.value)}>
            <option value="">Todos os pastos</option>
            {pastos.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nome}
              </option>
            ))}
          </select>
        )}
        <button type="button" className="secondary-button" onClick={() => void pesquisar()} disabled={carregando}>
          Pesquisar
        </button>
      </div>

      <div className="selecao-resumo">
        <span>
          <strong>{selecionados.size}</strong> bovino(s) selecionado(s)
        </span>
        {selecionados.size > 0 && (
          <>
            <span className="chips">
              {[...selecionados.values()].slice(0, 12).map((b) => (
                <button
                  type="button"
                  key={b.id}
                  className="chip"
                  title="Remover da seleção"
                  onClick={() => alternar(b, false)}
                >
                  {b.identificacao} ✕
                </button>
              ))}
              {selecionados.size > 12 && <span>+{selecionados.size - 12}</span>}
            </span>
            <button type="button" className="link-button" onClick={() => aoMudar(new Map())}>
              Limpar seleção
            </button>
          </>
        )}
      </div>

      <Mensagens erro={erro} />
      {carregando && <Carregando texto="Pesquisando…" />}
      {!resultado && !carregando && <Vazio>Pesquise ou aplique um filtro para listar os bovinos.</Vazio>}
      {resultado && !carregando && (
        <>
          {itens.length === 0 ? (
            <Vazio>Nenhum bovino ativo encontrado com esses critérios.</Vazio>
          ) : (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th className="col-check">
                      <input
                        type="checkbox"
                        aria-label="Selecionar todos desta página"
                        checked={todosMarcados}
                        onChange={(e) => alternarPagina(e.target.checked)}
                      />
                    </th>
                    <th>Identificação</th>
                    <th>Marca</th>
                    <th>Sexo</th>
                    <th>Pasto atual</th>
                  </tr>
                </thead>
                <tbody>
                  {itens.map((b) => (
                    <tr key={b.id} className={selecionados.has(b.id) ? 'linha-selecionada' : ''}>
                      <td className="col-check">
                        <input
                          type="checkbox"
                          aria-label={`Selecionar ${b.identificacao}`}
                          checked={selecionados.has(b.id)}
                          onChange={(e) => alternar(b, e.target.checked)}
                        />
                      </td>
                      <td data-rotulo="Identificação">{b.identificacao}</td>
                      <td data-rotulo="Marca">{b.marca ?? '—'}</td>
                      <td data-rotulo="Sexo">{b.sexo ?? '—'}</td>
                      <td data-rotulo="Pasto atual">{b.pasto_nome ?? ROTULO_ALOCACAO[b.situacao_alocacao]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Paginacao
            pagina={resultado.pagina}
            porPagina={resultado.por_pagina}
            total={resultado.total}
            aoMudar={(p) => void pesquisar(p)}
          />
        </>
      )}
    </div>
  )
}
