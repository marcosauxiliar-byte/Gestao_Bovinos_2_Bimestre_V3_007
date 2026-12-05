// Componentes reutilizáveis de interface.
import { useCallback, useEffect, useId, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { mensagemDeErro } from '../api/cliente'

/* ------------------------------------------------------------------ dados */

/** Carrega dados da API e expõe recarregar; ignora respostas de requisições obsoletas. */
// eslint-disable-next-line react-refresh/only-export-components
export function useDados<T>(carregar: (() => Promise<T>) | null, deps: unknown[]) {
  const [dados, setDados] = useState<T | null>(null)
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(carregar !== null)
  const versao = useRef(0)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const executar = useCallback(carregar ?? (async () => null as T), deps)
  const ativo = carregar !== null

  const recarregar = useCallback(async () => {
    if (!ativo) return
    const minha = ++versao.current
    setCarregando(true)
    try {
      const r = await executar()
      if (minha === versao.current) {
        setDados(r)
        setErro('')
      }
    } catch (e) {
      if (minha === versao.current) setErro(mensagemDeErro(e))
    } finally {
      if (minha === versao.current) setCarregando(false)
    }
  }, [executar, ativo])

  useEffect(() => {
    void recarregar()
  }, [recarregar])

  return { dados, erro, carregando, recarregar, setDados }
}

/** Executa uma ação assíncrona controlando ocupado/erro/sucesso. */
// eslint-disable-next-line react-refresh/only-export-components
export function useAcao() {
  const [ocupado, setOcupado] = useState(false)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const executar = useCallback(async <T,>(fn: () => Promise<T>, mensagem?: string): Promise<T | undefined> => {
    setOcupado(true)
    setErro('')
    setSucesso('')
    try {
      const r = await fn()
      if (mensagem) setSucesso(mensagem)
      return r
    } catch (e) {
      setErro(mensagemDeErro(e))
      return undefined
    } finally {
      setOcupado(false)
    }
  }, [])
  const limpar = useCallback(() => {
    setErro('')
    setSucesso('')
  }, [])
  return { ocupado, erro, sucesso, executar, limpar, setErro, setSucesso }
}

/* ------------------------------------------------------------------ estrutura */

export function Cabecalho({ titulo, descricao, children }: { titulo: string; descricao?: string; children?: ReactNode }) {
  return (
    <div className="page-header">
      <div>
        <h1>{titulo}</h1>
        {descricao && <p>{descricao}</p>}
      </div>
      {children && <div className="page-actions">{children}</div>}
    </div>
  )
}

export function Painel({
  titulo,
  acoes,
  children,
  className = '',
}: {
  titulo?: ReactNode
  acoes?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`panel ${className}`}>
      {(titulo || acoes) && (
        <div className="panel-header">
          {titulo && <h2>{titulo}</h2>}
          {acoes && <div className="panel-actions">{acoes}</div>}
        </div>
      )}
      {children}
    </section>
  )
}

export function Mensagens({ erro, sucesso }: { erro?: string; sucesso?: string }) {
  return (
    <>
      {erro && (
        <p className="alert alert-erro" role="alert">
          {erro}
        </p>
      )}
      {sucesso && (
        <p className="alert alert-sucesso" role="status">
          {sucesso}
        </p>
      )}
    </>
  )
}

export function Carregando({ texto = 'Carregando…' }: { texto?: string }) {
  return (
    <p className="carregando" role="status">
      {texto}
    </p>
  )
}

export function Vazio({ children }: { children: ReactNode }) {
  return <p className="vazio">{children}</p>
}

/* ------------------------------------------------------------------ formulários */

interface PropsCampo {
  nome: string
  rotulo: string
  tipo?: string
  obrigatorio?: boolean
  valor?: string | number | null
  opcoes?: (string | { valor: string; rotulo: string })[]
  vazio?: string
  min?: string | number
  max?: string | number
  passo?: string
  multilinha?: boolean
  ajuda?: string
  largo?: boolean
  maxLength?: number
  placeholder?: string
  desabilitado?: boolean
  autoComplete?: string
  aoMudar?: (valor: string) => void
}

export function Campo(p: PropsCampo) {
  const id = useId()
  const comum = {
    id,
    name: p.nome,
    required: p.obrigatorio,
    disabled: p.desabilitado,
    defaultValue: p.valor === null || p.valor === undefined ? '' : String(p.valor),
    onChange: p.aoMudar
      ? (e: { target: { value: string } }) => p.aoMudar?.(e.target.value)
      : undefined,
    'aria-describedby': p.ajuda ? `${id}-ajuda` : undefined,
  }
  let controle: ReactNode
  if (p.opcoes) {
    controle = (
      <select {...comum}>
        <option value="">{p.vazio ?? 'Selecione'}</option>
        {p.opcoes.map((o) => {
          const valor = typeof o === 'string' ? o : o.valor
          const rotulo = typeof o === 'string' ? o : o.rotulo
          return (
            <option key={valor} value={valor}>
              {rotulo}
            </option>
          )
        })}
      </select>
    )
  } else if (p.multilinha) {
    controle = <textarea {...comum} rows={3} maxLength={p.maxLength} placeholder={p.placeholder} />
  } else {
    controle = (
      <input
        {...comum}
        type={p.tipo ?? 'text'}
        min={p.min}
        max={p.max}
        step={p.passo}
        maxLength={p.maxLength}
        placeholder={p.placeholder}
        autoComplete={p.autoComplete}
        inputMode={p.tipo === 'number' && p.passo && p.passo !== '1' ? 'decimal' : undefined}
      />
    )
  }
  return (
    <div className={`form-group${p.largo ? ' form-group-wide' : ''}`}>
      <label htmlFor={id}>
        {p.rotulo}
        {p.obrigatorio && <span className="obrigatorio"> *</span>}
      </label>
      {controle}
      {p.ajuda && (
        <small id={`${id}-ajuda`} className="ajuda">
          {p.ajuda}
        </small>
      )}
    </div>
  )
}

export function Formulario({
  aoEnviar,
  children,
  botao = 'Salvar',
  ocupado,
  erro,
  sucesso,
  extras,
}: {
  aoEnviar: (form: HTMLFormElement) => void | Promise<void>
  children: ReactNode
  botao?: string
  ocupado?: boolean
  erro?: string
  sucesso?: string
  extras?: ReactNode
}) {
  return (
    <form
      className="form-grid"
      onSubmit={(e: FormEvent<HTMLFormElement>) => {
        e.preventDefault()
        void aoEnviar(e.currentTarget)
      }}
    >
      {children}
      <div className="form-actions">
        <button className="primary-button" disabled={ocupado}>
          {ocupado ? 'Salvando…' : botao}
        </button>
        {extras}
      </div>
      <div className="form-group-wide">
        <Mensagens erro={erro} sucesso={sucesso} />
      </div>
    </form>
  )
}

/* ------------------------------------------------------------------ diálogo */

export function Dialogo({
  titulo,
  aberto,
  aoFechar,
  children,
}: {
  titulo: string
  aberto: boolean
  aoFechar: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (aberto && !d.open) d.showModal()
    if (!aberto && d.open) d.close()
  }, [aberto])
  return (
    <dialog ref={ref} className="dialogo" onClose={aoFechar} aria-label={titulo}>
      <div className="dialogo-cabecalho">
        <h2>{titulo}</h2>
        <button type="button" className="icon-button" aria-label="Fechar" onClick={aoFechar}>
          ✕
        </button>
      </div>
      {aberto && children}
    </dialog>
  )
}

/**
 * Confirmação de operação que exige motivo (inativar, cancelar, estornar...).
 * `campos` permite incluir campos adicionais no mesmo formulário.
 */
export function DialogoMotivo({
  titulo,
  descricao,
  aberto,
  aoFechar,
  aoConfirmar,
  botao = 'Confirmar',
  campos,
  motivoObrigatorio = true,
  semMotivo = false,
  minimo = 3,
}: {
  titulo: string
  descricao?: ReactNode
  aberto: boolean
  aoFechar: () => void
  aoConfirmar: (dados: Record<string, string>) => Promise<unknown>
  botao?: string
  campos?: ReactNode
  motivoObrigatorio?: boolean
  semMotivo?: boolean
  minimo?: number
}) {
  const acao = useAcao()
  return (
    <Dialogo titulo={titulo} aberto={aberto} aoFechar={aoFechar}>
      {descricao && <div className="dialogo-descricao">{descricao}</div>}
      <form
        className="form-grid"
        onSubmit={async (e) => {
          e.preventDefault()
          const dados: Record<string, string> = {}
          new FormData(e.currentTarget).forEach((v, k) => {
            if (String(v).trim()) dados[k] = String(v).trim()
          })
          const r = await acao.executar(() => aoConfirmar(dados))
          if (r !== undefined) aoFechar()
        }}
      >
        {campos}
        {!semMotivo && (
          <div className="form-group form-group-wide">
            <label htmlFor="dialogo-motivo">Motivo{motivoObrigatorio && <span className="obrigatorio"> *</span>}</label>
            <textarea id="dialogo-motivo" name="motivo" rows={3} required={motivoObrigatorio} minLength={minimo} maxLength={500} />
          </div>
        )}
        <div className="form-actions">
          <button className="primary-button" disabled={acao.ocupado}>
            {acao.ocupado ? 'Processando…' : botao}
          </button>
          <button type="button" className="secondary-button" onClick={aoFechar}>
            Voltar
          </button>
        </div>
        <div className="form-group-wide">
          <Mensagens erro={acao.erro} />
        </div>
      </form>
    </Dialogo>
  )
}

/* ------------------------------------------------------------------ tabela e paginação */

export interface Coluna<T> {
  titulo: string
  valor: (item: T) => ReactNode
  classe?: string
}

export function Tabela<T extends { id: string }>({
  itens,
  colunas,
  acoes,
  vazio = 'Nenhum registro encontrado.',
  linhaClasse,
}: {
  itens: T[]
  colunas: Coluna<T>[]
  acoes?: (item: T) => ReactNode
  vazio?: string
  linhaClasse?: (item: T) => string
}) {
  if (!itens.length) return <Vazio>{vazio}</Vazio>
  return (
    <div className="table-container">
      <table>
        <thead>
          <tr>
            {colunas.map((c) => (
              <th key={c.titulo} className={c.classe}>
                {c.titulo}
              </th>
            ))}
            {acoes && <th className="col-acoes">Ações</th>}
          </tr>
        </thead>
        <tbody>
          {itens.map((item) => (
            <tr key={item.id} className={linhaClasse?.(item)}>
              {colunas.map((c) => (
                <td key={c.titulo} data-rotulo={c.titulo} className={c.classe}>
                  {c.valor(item)}
                </td>
              ))}
              {acoes && (
                <td className="col-acoes" data-rotulo="Ações">
                  <div className="acoes-linha">{acoes(item)}</div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Paginacao({
  pagina,
  porPagina,
  total,
  aoMudar,
}: {
  pagina: number
  porPagina: number
  total: number
  aoMudar: (pagina: number) => void
}) {
  const paginas = Math.max(1, Math.ceil(total / porPagina))
  if (total <= porPagina) return <p className="paginacao-info">{total} registro(s)</p>
  const inicio = (pagina - 1) * porPagina + 1
  const fim = Math.min(total, pagina * porPagina)
  return (
    <nav className="paginacao" aria-label="Paginação">
      <span className="paginacao-info">
        {inicio}–{fim} de {total}
      </span>
      <button type="button" className="secondary-button" disabled={pagina <= 1} onClick={() => aoMudar(pagina - 1)}>
        ‹ Anterior
      </button>
      <span>
        Página {pagina} de {paginas}
      </span>
      <button
        type="button"
        className="secondary-button"
        disabled={pagina >= paginas}
        onClick={() => aoMudar(pagina + 1)}
      >
        Próxima ›
      </button>
    </nav>
  )
}

/** Pagina uma lista já carregada (para listas curtas vindas da API sem paginação). */
// eslint-disable-next-line react-refresh/only-export-components
export function usePaginaLocal<T>(itens: T[], porPagina = 20) {
  const [pagina, setPagina] = useState(1)
  const paginas = Math.max(1, Math.ceil(itens.length / porPagina))
  const atual = Math.min(pagina, paginas)
  return {
    visiveis: itens.slice((atual - 1) * porPagina, atual * porPagina),
    controle: <Paginacao pagina={atual} porPagina={porPagina} total={itens.length} aoMudar={setPagina} />,
    irPara: setPagina,
  }
}

/* ------------------------------------------------------------------ indicadores visuais */

export type Tom = 'verde' | 'amarelo' | 'vermelho' | 'cinza' | 'azul'

export function Selo({ tom = 'cinza', children }: { tom?: Tom; children: ReactNode }) {
  return <span className={`selo selo-${tom}`}>{children}</span>
}

export function BarraOcupacao({ ocupacao, capacidade }: { ocupacao: number; capacidade: number }) {
  const taxa = capacidade ? Math.min(100, (ocupacao / capacidade) * 100) : 0
  const tom = taxa >= 100 ? 'vermelho' : taxa >= 90 ? 'amarelo' : 'verde'
  return (
    <div className="ocupacao">
      <div
        className="barra"
        role="progressbar"
        aria-valuenow={Math.round(taxa)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Ocupação ${Math.round(taxa)}%`}
      >
        <div className={`barra-preenchida barra-${tom}`} style={{ width: `${taxa}%` }} />
      </div>
      <span className="ocupacao-texto">
        {ocupacao}/{capacidade} ({Math.round(taxa)}%)
      </span>
    </div>
  )
}

export function CartaoIndicador({
  rotulo,
  valor,
  para,
  tom,
  dica,
}: {
  rotulo: string
  valor: ReactNode
  para?: string
  tom?: Tom
  dica?: string
}) {
  const conteudo = (
    <>
      <span>{rotulo}</span>
      <strong>{valor}</strong>
    </>
  )
  const classe = `card${tom ? ` card-${tom}` : ''}${para ? ' card-link' : ''}`
  return para ? (
    <Link to={para} className={classe} title={dica}>
      {conteudo}
    </Link>
  ) : (
    <div className={classe} title={dica}>
      {conteudo}
    </div>
  )
}

export function Abas<T extends string>({
  abas,
  ativa,
  aoMudar,
}: {
  abas: { id: T; rotulo: string; contador?: number }[]
  ativa: T
  aoMudar: (id: T) => void
}) {
  return (
    <div className="abas" role="tablist">
      {abas.map((a) => (
        <button
          key={a.id}
          type="button"
          role="tab"
          aria-selected={ativa === a.id}
          className={`aba${ativa === a.id ? ' aba-ativa' : ''}`}
          onClick={() => aoMudar(a.id)}
        >
          {a.rotulo}
          {a.contador !== undefined && <span className="aba-contador">{a.contador}</span>}
        </button>
      ))}
    </div>
  )
}
