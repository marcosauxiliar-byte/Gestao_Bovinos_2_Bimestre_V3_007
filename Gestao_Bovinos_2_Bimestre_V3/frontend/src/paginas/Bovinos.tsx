// Pesquisa de bovinos (paginada; só lista após pesquisa ou filtro) e cadastro de novo bovino.
import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, consulta } from '../api/cliente'
import type { Bovino, Lista, Pagina, Pasto } from '../api/tipos'
import {
  Cabecalho,
  Campo,
  Carregando,
  Formulario,
  Mensagens,
  Painel,
  Paginacao,
  Selo,
  Tabela,
  Vazio,
  useAcao,
  useDados,
} from '../componentes/ui'
import type { Tom } from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { comNumeros, dadosDoFormulario, data, hoje, peso, ROTULO_ALOCACAO, SEXOS } from '../util/formato'

const POR_PAGINA = 25
const FILTROS = ['q', 'grupo', 'sexo', 'situacao_alocacao', 'pasto_id'] as const

const GRUPOS: Record<string, string> = {
  todos: 'Todos os cadastros',
  rebanho: 'Rebanho atual (ativos e vivos)',
  vendidos: 'Vendidos',
  mortos: 'Mortos',
  inativos: 'Inativos',
}

// eslint-disable-next-line react-refresh/only-export-components
export function situacaoBovino(b: Bovino): { texto: string; tom: Tom } {
  if (!b.ativo) return { texto: 'Inativo', tom: 'cinza' }
  if (b.condicao === 'MORTO') return { texto: 'Morto', tom: 'vermelho' }
  if (b.condicao === 'VENDIDO') return { texto: 'Vendido', tom: 'azul' }
  return { texto: 'Ativo', tom: 'verde' }
}

export default function Bovinos() {
  const { pode } = useSessao()
  const [params, setParams] = useSearchParams()
  const [resultado, setResultado] = useState<Pagina<Bovino> | null>(null)
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)
  const [texto, setTexto] = useState(params.get('q') ?? '')
  const pastos = useDados(
    pode('pastos.consultar') ? () => api.get<Lista<Pasto>>('/pastos').then((r) => r.itens) : null,
    [],
  )

  const pagina = Number(params.get('pagina') ?? '1') || 1
  const temFiltro = FILTROS.some((f) => params.get(f))
  const chave = params.toString()

  useEffect(() => {
    if (!temFiltro) {
      setResultado(null)
      return
    }
    let cancelado = false
    setCarregando(true)
    setErro('')
    const grupo = params.get('grupo')
    api
      .get<Pagina<Bovino>>(
        '/bovinos' +
          consulta({
            q: params.get('q'),
            grupo: grupo === 'todos' ? '' : grupo,
            sexo: params.get('sexo'),
            situacao_alocacao: params.get('situacao_alocacao'),
            pasto_id: params.get('pasto_id'),
            pagina,
            por_pagina: POR_PAGINA,
          }),
      )
      .then((r) => !cancelado && setResultado(r))
      .catch((e: Error) => !cancelado && setErro(e.message))
      .finally(() => !cancelado && setCarregando(false))
    return () => {
      cancelado = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave])

  function definir(campo: string, valor: string) {
    const novo = new URLSearchParams(params)
    if (valor) novo.set(campo, valor)
    else novo.delete(campo)
    novo.delete('pagina')
    setParams(novo)
  }

  return (
    <>
      <Cabecalho titulo="Bovinos" descricao="Pesquise o rebanho por identificação, marca ou raça, ou use os filtros.">
        {pode('bovinos.cadastrar') && (
          <Link className="primary-button" to="/bovinos/novo">
            + Novo bovino
          </Link>
        )}
      </Cabecalho>

      <Painel>
        <form
          className="filters"
          role="search"
          onSubmit={(e) => {
            e.preventDefault()
            const novo = new URLSearchParams(params)
            if (texto.trim()) novo.set('q', texto.trim())
            else novo.delete('q')
            if (!novo.get('grupo')) novo.set('grupo', 'rebanho')
            novo.delete('pagina')
            setParams(novo)
          }}
        >
          <input
            className="search-input"
            aria-label="Pesquisar por identificação, marca ou raça"
            placeholder="Identificação, marca ou raça"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
          />
          <select aria-label="Grupo" value={params.get('grupo') ?? ''} onChange={(e) => definir('grupo', e.target.value)}>
            <option value="">Grupo…</option>
            {Object.entries(GRUPOS).map(([v, r]) => (
              <option key={v} value={v}>
                {r}
              </option>
            ))}
          </select>
          <select aria-label="Sexo" value={params.get('sexo') ?? ''} onChange={(e) => definir('sexo', e.target.value)}>
            <option value="">Ambos os sexos</option>
            {SEXOS.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
          <select
            aria-label="Situação de alocação"
            value={params.get('situacao_alocacao') ?? ''}
            onChange={(e) => definir('situacao_alocacao', e.target.value)}
          >
            <option value="">Qualquer alocação</option>
            <option value="ALOCADO">Alocados</option>
            <option value="PENDENTE">Pendentes de alocação</option>
            <option value="NAO_SE_APLICA">Não se aplica (vendidos/mortos)</option>
          </select>
          {pastos.dados && pastos.dados.length > 0 && (
            <select aria-label="Pasto" value={params.get('pasto_id') ?? ''} onChange={(e) => definir('pasto_id', e.target.value)}>
              <option value="">Todos os pastos</option>
              {pastos.dados.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nome}
                </option>
              ))}
            </select>
          )}
          <button className="primary-button">Pesquisar</button>
          {temFiltro && (
            <button
              type="button"
              className="secondary-button"
              onClick={() => {
                setTexto('')
                setParams(new URLSearchParams())
              }}
            >
              Limpar
            </button>
          )}
        </form>
      </Painel>

      <Painel titulo="Resultado">
        <Mensagens erro={erro} />
        {!temFiltro && <Vazio>Digite um termo ou escolha um filtro para listar os bovinos.</Vazio>}
        {carregando && <Carregando texto="Pesquisando…" />}
        {resultado && !carregando && (
          <>
            <Tabela
              itens={resultado.itens}
              vazio="Nenhum bovino encontrado com esses critérios."
              colunas={[
                { titulo: 'Identificação', valor: (b) => <Link to={`/bovinos/${b.id}`}>{b.identificacao}</Link> },
                { titulo: 'Marca', valor: (b) => b.marca ?? '—' },
                { titulo: 'Sexo', valor: (b) => b.sexo ?? '—' },
                { titulo: 'Raça', valor: (b) => b.raca ?? '—' },
                { titulo: 'Nascimento', valor: (b) => data(b.data_nascimento) },
                { titulo: 'Peso', valor: (b) => peso(b.peso_kg) },
                {
                  titulo: 'Pasto',
                  valor: (b) =>
                    b.pasto_nome ??
                    (b.situacao_alocacao === 'PENDENTE' ? (
                      <Selo tom="amarelo">Pendente de alocação</Selo>
                    ) : (
                      ROTULO_ALOCACAO[b.situacao_alocacao]
                    )),
                },
                {
                  titulo: 'Situação',
                  valor: (b) => {
                    const s = situacaoBovino(b)
                    return <Selo tom={s.tom}>{s.texto}</Selo>
                  },
                },
              ]}
              acoes={(b) => (
                <Link className="action-button" to={`/bovinos/${b.id}`}>
                  Ficha
                </Link>
              )}
            />
            <Paginacao
              pagina={resultado.pagina}
              porPagina={resultado.por_pagina}
              total={resultado.total}
              aoMudar={(p) => {
                const novo = new URLSearchParams(params)
                novo.set('pagina', String(p))
                setParams(novo)
              }}
            />
          </>
        )}
      </Painel>
    </>
  )
}

/** Campos cadastrais compartilhados entre cadastro e edição (pasto NÃO é informado aqui). */
export function CamposBovino({ bovino, comIdentificacao }: { bovino?: Bovino; comIdentificacao: boolean }) {
  return (
    <>
      {comIdentificacao && <Campo nome="identificacao" rotulo="Identificação (brinco)" obrigatorio maxLength={40} />}
      <Campo nome="marca" rotulo="Marca" obrigatorio maxLength={60} valor={bovino?.marca} />
      <Campo nome="sexo" rotulo="Sexo" obrigatorio opcoes={SEXOS} valor={bovino?.sexo} />
      <Campo nome="raca" rotulo="Raça" obrigatorio maxLength={60} valor={bovino?.raca} />
      <Campo
        nome="data_nascimento"
        rotulo="Data de nascimento"
        tipo="date"
        obrigatorio
        max={hoje()}
        valor={bovino?.data_nascimento}
        ajuda="Não pode ser posterior à data de hoje."
      />
      <Campo
        nome="peso_kg"
        rotulo="Peso (kg)"
        tipo="number"
        obrigatorio
        min="0.01"
        max="3000"
        passo="0.01"
        valor={bovino?.peso_kg}
        ajuda="Aceita decimais, ex.: 352,75"
      />
    </>
  )
}

/** Valida a data de nascimento no cliente (o backend também valida). */
// eslint-disable-next-line react-refresh/only-export-components
export function validarNascimento(d: Record<string, string>): string {
  if (d.data_nascimento && d.data_nascimento > hoje()) return 'A data de nascimento não pode ser futura.'
  return ''
}

export function NovoBovino() {
  const navegar = useNavigate()
  const acao = useAcao()
  return (
    <>
      <Cabecalho titulo="Novo bovino" descricao="O bovino é cadastrado ativo, vivo e pendente de alocação.">
        <Link to="/bovinos" className="secondary-button">
          Voltar
        </Link>
      </Cabecalho>
      <Painel titulo="Dados do bovino">
        <p className="nota">
          O pasto não é escolhido no cadastro: depois de salvar, faça a primeira alocação em{' '}
          <strong>Movimentação de pastos</strong>.
        </p>
        <Formulario
          ocupado={acao.ocupado}
          erro={acao.erro}
          aoEnviar={async (form) => {
            const d = dadosDoFormulario(form)
            const invalido = validarNascimento(d)
            if (invalido) return acao.setErro(invalido)
            const b = await acao.executar(() => api.post<Bovino>('/bovinos', comNumeros(d, ['peso_kg'])))
            if (b) navegar(`/bovinos/${b.id}`, { state: { criado: true } })
          }}
        >
          <CamposBovino comIdentificacao />
        </Formulario>
      </Painel>
    </>
  )
}

