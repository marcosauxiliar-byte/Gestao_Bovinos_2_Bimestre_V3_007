// Funcionários (exclusivo do gerente): cadastro, acesso opcional ao sistema, convite e permissões individuais.
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Funcionario, Lista, PermissaoCatalogo, ResultadoConvite } from '../api/tipos'
import {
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
} from '../componentes/ui'
import type { Tom } from '../componentes/ui'
import { dadosDoFormulario, data, dataHora, hoje, ROTULO_ACESSO, TIPOS_VINCULO } from '../util/formato'

const TOM_ACESSO: Record<string, Tom> = {
  ATIVO: 'verde',
  CONVITE_PENDENTE: 'amarelo',
  CONVITE_EXPIRADO: 'vermelho',
  SEM_CONVITE: 'vermelho',
  SEM_ACESSO: 'cinza',
}

function SeloAcesso({ f }: { f: Funcionario }) {
  const s = f.situacao_acesso ?? (f.acesso_sistema ? 'ATIVO' : 'SEM_ACESSO')
  return <Selo tom={TOM_ACESSO[s]}>{ROTULO_ACESSO[s]}</Selo>
}

/** Resultado do envio do convite: sem SMTP, o código é exibido para o gerente entregar pessoalmente. */
function AvisoConvite({ convite }: { convite: ResultadoConvite }) {
  const link = `${location.origin}/?convite=${encodeURIComponent(convite.codigo ?? '')}`
  return (
    <div className={`alert ${convite.envio === 'FALHOU' ? 'alert-erro' : 'alert-sucesso'}`} role="status">
      <p>{convite.mensagem}</p>
      {convite.codigo && (
        <>
          <p>
            Código de convite: <code className="codigo">{convite.codigo}</code>
          </p>
          <p>
            Link de aceite: <code className="codigo">{link}</code>{' '}
            <button type="button" className="link-button" onClick={() => void navigator.clipboard?.writeText(link)}>
              Copiar
            </button>
          </p>
          <p className="texto-secundario">Válido até {dataHora(convite.expira_em)}. Entregue apenas ao funcionário.</p>
        </>
      )}
    </div>
  )
}

function CamposFuncionario({ f }: { f?: Funcionario }) {
  return (
    <>
      <Campo nome="nome" rotulo="Nome completo" obrigatorio maxLength={100} valor={f?.nome} />
      <Campo nome="funcao" rotulo="Função" obrigatorio maxLength={60} valor={f?.funcao} placeholder="Ex.: vaqueiro, tratorista" />
      <Campo nome="tipo_vinculo" rotulo="Tipo de vínculo" obrigatorio opcoes={TIPOS_VINCULO} valor={f?.tipo_vinculo} />
      <Campo nome="data_inicio" rotulo="Data de início" tipo="date" obrigatorio max={hoje()} valor={f?.data_inicio ?? hoje()} />
      <Campo nome="telefone" rotulo="Telefone" tipo="tel" maxLength={20} valor={f?.telefone} placeholder="(00) 00000-0000" />
      <Campo nome="cpf" rotulo="CPF" maxLength={14} valor={f?.cpf} placeholder="000.000.000-00" ajuda="Opcional." />
      <Campo nome="observacoes" rotulo="Observações" multilinha largo maxLength={500} valor={f?.observacoes} />
    </>
  )
}

/** Editor de permissões agrupado por módulo (menor privilégio: começa no padrão do perfil). */
function EditorPermissoes({
  catalogo,
  marcadas,
  aoMudar,
}: {
  catalogo: PermissaoCatalogo[]
  marcadas: Set<string>
  aoMudar: (novas: Set<string>) => void
}) {
  const modulos = [...new Set(catalogo.filter((p) => p.delegavel).map((p) => p.modulo))]
  const alternar = (codigo: string, sim: boolean) => {
    const n = new Set(marcadas)
    if (sim) n.add(codigo)
    else n.delete(codigo)
    aoMudar(n)
  }
  return (
    <div className="permissoes-grade">
      {modulos.map((m) => {
        const doModulo = catalogo.filter((p) => p.modulo === m && p.delegavel)
        const todas = doModulo.every((p) => marcadas.has(p.codigo))
        return (
          <fieldset key={m} className="permissoes-modulo">
            <legend>
              <label>
                <input
                  type="checkbox"
                  checked={todas}
                  onChange={(e) => {
                    const n = new Set(marcadas)
                    doModulo.forEach((p) => (e.target.checked ? n.add(p.codigo) : n.delete(p.codigo)))
                    aoMudar(n)
                  }}
                />{' '}
                {m}
              </label>
            </legend>
            {doModulo.map((p) => (
              <label key={p.codigo} className="check-inline">
                <input type="checkbox" checked={marcadas.has(p.codigo)} onChange={(e) => alternar(p.codigo, e.target.checked)} />{' '}
                {p.descricao}
              </label>
            ))}
          </fieldset>
        )
      })}
      <p className="nota">
        Exclusivas do gerente (não delegáveis):{' '}
        {catalogo
          .filter((p) => !p.delegavel)
          .map((p) => p.descricao)
          .join('; ')}
        .
      </p>
    </div>
  )
}

/** Converte o conjunto marcado em concessões/retiradas relativas ao padrão do perfil. */
function diferencas(catalogo: PermissaoCatalogo[], marcadas: Set<string>): Record<string, boolean> {
  const r: Record<string, boolean> = {}
  for (const p of catalogo) {
    if (!p.delegavel) continue
    if (marcadas.has(p.codigo) !== p.padrao) r[p.codigo] = marcadas.has(p.codigo)
  }
  return r
}

export default function Funcionarios() {
  const [inativos, setInativos] = useState(false)
  const lista = useDados(() => api.get<Lista<Funcionario>>(inativos ? '/funcionarios' : '/funcionarios?ativo=true').then((r) => r.itens), [inativos])
  return (
    <>
      <Cabecalho
        titulo="Funcionários"
        descricao="Equipe da propriedade. O acesso ao sistema é opcional: quem não tem acesso continua recebendo atividades."
      >
        <Link className="primary-button" to="/funcionarios/novo">
          + Novo funcionário
        </Link>
      </Cabecalho>
      <Painel
        titulo="Equipe"
        acoes={
          <label className="check-inline">
            <input type="checkbox" checked={inativos} onChange={(e) => setInativos(e.target.checked)} /> Mostrar inativos
          </label>
        }
      >
        <Mensagens erro={lista.erro} />
        {lista.carregando && !lista.dados ? (
          <Carregando />
        ) : (
          <Tabela
            itens={lista.dados ?? []}
            vazio="Nenhum funcionário cadastrado."
            linhaClasse={(f) => (f.ativo ? '' : 'linha-anulada')}
            colunas={[
              { titulo: 'Nome', valor: (f) => <Link to={`/funcionarios/${f.id}`}>{f.nome}</Link> },
              { titulo: 'Função', valor: (f) => f.funcao },
              { titulo: 'Vínculo', valor: (f) => f.tipo_vinculo },
              { titulo: 'Início', valor: (f) => data(f.data_inicio) },
              { titulo: 'Acesso ao sistema', valor: (f) => (f.gerente ? <Selo tom="azul">Gerente</Selo> : <SeloAcesso f={f} />) },
              { titulo: 'Cadastro', valor: (f) => (f.ativo ? <Selo tom="verde">Ativo</Selo> : <Selo tom="cinza">Inativo</Selo>) },
            ]}
            acoes={(f) => (
              <Link className="action-button" to={`/funcionarios/${f.id}`}>
                Abrir
              </Link>
            )}
          />
        )}
      </Painel>
    </>
  )
}

export function NovoFuncionario() {
  const navegar = useNavigate()
  const catalogo = useDados(() => api.get<Lista<PermissaoCatalogo>>('/permissoes').then((r) => r.itens), [])
  const [acesso, setAcesso] = useState(false)
  const [marcadas, setMarcadas] = useState<Set<string> | null>(null)
  const [convite, setConvite] = useState<{ f: Funcionario; c: ResultadoConvite } | null>(null)
  const acao = useAcao()
  const cat = catalogo.dados ?? []
  const atuais = marcadas ?? new Set(cat.filter((p) => p.padrao).map((p) => p.codigo))

  if (convite)
    return (
      <>
        <Cabecalho titulo="Funcionário cadastrado" />
        <Painel>
          <AvisoConvite convite={convite.c} />
          <Link className="primary-button" to={`/funcionarios/${convite.f.id}`}>
            Abrir cadastro de {convite.f.nome}
          </Link>
        </Painel>
      </>
    )

  return (
    <>
      <Cabecalho titulo="Novo funcionário" descricao="Cadastro da pessoa; o acesso ao sistema é opcional.">
        <Link to="/funcionarios" className="secondary-button">
          Voltar
        </Link>
      </Cabecalho>
      <Painel>
        <Formulario
          ocupado={acao.ocupado}
          erro={acao.erro}
          botao={acesso ? 'Cadastrar e enviar convite' : 'Cadastrar funcionário'}
          aoEnviar={async (form) => {
            const d: Record<string, unknown> = dadosDoFormulario(form)
            delete d.acesso
            if (acesso) {
              d.acesso_sistema = true
              d.permissoes = diferencas(cat, atuais)
            } else delete d.email
            const f = await acao.executar(() => api.post<Funcionario>('/funcionarios', d))
            if (!f) return
            if (f.convite) setConvite({ f, c: f.convite })
            else navegar(`/funcionarios/${f.id}`)
          }}
        >
          <CamposFuncionario />
          <fieldset className="form-group-wide bloco-acesso">
            <legend>Acesso ao sistema</legend>
            <label className="check-inline">
              <input type="radio" name="acesso" checked={!acesso} onChange={() => setAcesso(false)} /> Não — apenas cadastro
              (sem e-mail, sem senha, sem convite)
            </label>
            <label className="check-inline">
              <input type="radio" name="acesso" checked={acesso} onChange={() => setAcesso(true)} /> Sim — enviar convite para
              criar senha
            </label>
            {acesso && (
              <>
                <Campo nome="email" rotulo="E-mail do funcionário" tipo="email" obrigatorio largo maxLength={254} />
                <h3 className="subtitulo">Permissões</h3>
                {catalogo.carregando ? <Carregando /> : <EditorPermissoes catalogo={cat} marcadas={atuais} aoMudar={setMarcadas} />}
              </>
            )}
          </fieldset>
        </Formulario>
      </Painel>
    </>
  )
}

type Dialogo = '' | 'inativar' | 'revogar' | 'conceder'

export function DetalheFuncionario() {
  const { id = '' } = useParams()
  const [versao, setVersao] = useState(0)
  const func = useDados(() => api.get<Funcionario>(`/funcionarios/${id}`), [id, versao])
  const catalogo = useDados(() => api.get<Lista<PermissaoCatalogo>>('/permissoes').then((r) => r.itens), [])
  const [editando, setEditando] = useState(false)
  const [dialogo, setDialogo] = useState<Dialogo>('')
  const [aviso, setAviso] = useState('')
  const [convite, setConvite] = useState<ResultadoConvite | null>(null)
  const [marcadas, setMarcadas] = useState<Set<string> | null>(null)
  const edicao = useAcao()
  const acao = useAcao()
  const perms = useAcao()
  const f = func.dados
  const cat = catalogo.dados ?? []

  if (func.carregando && !f) return <Carregando />
  if (!f)
    return (
      <>
        <Cabecalho titulo="Funcionário" />
        <Mensagens erro={func.erro || 'Funcionário não encontrado.'} />
      </>
    )

  const efetivas = marcadas ?? new Set(f.permissoes?.efetivas ?? [])
  const recarregar = (msg: string) => {
    setAviso(msg)
    setMarcadas(null)
    setVersao((v) => v + 1)
  }

  return (
    <>
      <Cabecalho titulo={f.nome} descricao={`${f.funcao} · ${f.tipo_vinculo}`}>
        <Link to="/funcionarios" className="secondary-button">
          Voltar
        </Link>
      </Cabecalho>
      <Mensagens sucesso={aviso} erro={acao.erro} />
      {convite && <AvisoConvite convite={convite} />}

      <Painel
        titulo={
          <>
            Cadastro {f.ativo ? <Selo tom="verde">Ativo</Selo> : <Selo tom="cinza">Inativo</Selo>}
          </>
        }
        acoes={
          !f.gerente && (
            <>
              {f.ativo && !editando && (
                <button type="button" className="secondary-button" onClick={() => setEditando(true)}>
                  Editar
                </button>
              )}
              {f.ativo ? (
                <button type="button" className="secondary-button" onClick={() => setDialogo('inativar')}>
                  Inativar
                </button>
              ) : (
                <button
                  type="button"
                  className="secondary-button"
                  onClick={async () => {
                    if (await acao.executar(() => api.post(`/funcionarios/${f.id}/reativar`, {}))) recarregar('Funcionário reativado.')
                  }}
                >
                  Reativar
                </button>
              )}
            </>
          )
        }
      >
        {editando ? (
          <Formulario
            ocupado={edicao.ocupado}
            erro={edicao.erro}
            extras={
              <button type="button" className="secondary-button" onClick={() => setEditando(false)}>
                Cancelar
              </button>
            }
            aoEnviar={async (form) => {
              const d: Record<string, unknown> = dadosDoFormulario(form)
              if (await edicao.executar(() => api.patch(`/funcionarios/${f.id}`, d))) {
                setEditando(false)
                recarregar('Cadastro atualizado.')
              }
            }}
          >
            <CamposFuncionario f={f} />
            {!f.usuario_id && <Campo nome="email" rotulo="E-mail" tipo="email" maxLength={254} valor={f.email} />}
          </Formulario>
        ) : (
          <dl className="ficha">
            <div><dt>Função</dt><dd>{f.funcao}</dd></div>
            <div><dt>Vínculo</dt><dd>{f.tipo_vinculo}</dd></div>
            <div><dt>Início</dt><dd>{data(f.data_inicio)}</dd></div>
            <div><dt>Encerramento</dt><dd>{data(f.data_encerramento)}</dd></div>
            <div><dt>Telefone</dt><dd>{f.telefone ?? '—'}</dd></div>
            <div><dt>CPF</dt><dd>{f.cpf ? f.cpf.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, '$1.$2.$3-$4') : '—'}</dd></div>
            <div><dt>E-mail</dt><dd>{f.email ?? '—'}</dd></div>
            {!f.ativo && <div><dt>Motivo da inativação</dt><dd>{f.motivo_inativacao}</dd></div>}
            <div className="ficha-larga"><dt>Observações</dt><dd>{f.observacoes ?? '—'}</dd></div>
          </dl>
        )}
      </Painel>

      {!f.gerente && f.ativo && (
        <Painel titulo={<>Acesso ao sistema <SeloAcesso f={f} /></>}>
          {f.acesso_sistema ? (
            <>
              <p>
                Conta vinculada a <strong>{f.email}</strong>
                {f.ultimo_login_em && <> · último acesso em {dataHora(f.ultimo_login_em)}</>}.
              </p>
              <div className="form-actions">
                {f.situacao_acesso !== 'ATIVO' && (
                  <button
                    type="button"
                    className="secondary-button"
                    disabled={acao.ocupado}
                    onClick={async () => {
                      const r = await acao.executar(() => api.post<ResultadoConvite>(`/funcionarios/${f.id}/convite`, {}))
                      if (r) {
                        setConvite(r)
                        recarregar('Novo convite gerado.')
                      }
                    }}
                  >
                    Reenviar convite
                  </button>
                )}
                <button type="button" className="secondary-button perigo" onClick={() => setDialogo('revogar')}>
                  Revogar acesso
                </button>
              </div>
            </>
          ) : (
            <>
              <p>Este funcionário não acessa o sistema, mas pode receber e executar atividades.</p>
              <button type="button" className="primary-button" onClick={() => setDialogo('conceder')}>
                Conceder acesso
              </button>
            </>
          )}
        </Painel>
      )}

      {!f.gerente && f.acesso_sistema && f.ativo && (
        <Painel titulo="Permissões individuais">
          {catalogo.carregando ? (
            <Carregando />
          ) : (
            <>
              <EditorPermissoes catalogo={cat} marcadas={efetivas} aoMudar={setMarcadas} />
              <div className="form-actions">
                <button
                  type="button"
                  className="primary-button"
                  disabled={perms.ocupado || marcadas === null}
                  onClick={async () => {
                    // Envia só o que mudou em relação às permissões efetivas atuais.
                    const antes = new Set(f.permissoes?.efetivas ?? [])
                    const corpo: Record<string, boolean> = {}
                    cat.filter((p) => p.delegavel && antes.has(p.codigo) !== efetivas.has(p.codigo)).forEach((p) => (corpo[p.codigo] = efetivas.has(p.codigo)))
                    if (!Object.keys(corpo).length) return perms.setErro('Nenhuma alteração para salvar.')
                    if (await perms.executar(() => api.put(`/funcionarios/${f.id}/permissoes`, { permissoes: corpo }))) {
                      recarregar('Permissões salvas. O efeito é imediato.')
                    }
                  }}
                >
                  Salvar permissões
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => setMarcadas(new Set(cat.filter((p) => p.padrao).map((p) => p.codigo)))}
                >
                  Restaurar padrão (só as próprias atividades)
                </button>
              </div>
              <Mensagens erro={perms.erro} />
            </>
          )}
        </Painel>
      )}

      <DialogoMotivo
        titulo={`Inativar ${f.nome}`}
        aberto={dialogo === 'inativar'}
        aoFechar={() => setDialogo('')}
        botao="Inativar"
        descricao={<p>O acesso ao sistema também é encerrado. O histórico de atividades é preservado.</p>}
        campos={<Campo nome="data_encerramento" rotulo="Data de encerramento" tipo="date" max={hoje()} valor={hoje()} />}
        aoConfirmar={async (d) => {
          await api.post(`/funcionarios/${f.id}/inativar`, d)
          recarregar('Funcionário inativado.')
          return true
        }}
      />
      <DialogoMotivo
        titulo="Revogar acesso ao sistema"
        aberto={dialogo === 'revogar'}
        aoFechar={() => setDialogo('')}
        botao="Revogar acesso"
        descricao={
          <p>
            As sessões abertas são encerradas imediatamente. O cadastro continua <strong>ativo</strong> e o funcionário segue
            recebendo atividades.
          </p>
        }
        aoConfirmar={async (d) => {
          await api.post(`/funcionarios/${f.id}/acesso/revogar`, d)
          recarregar('Acesso revogado.')
          return true
        }}
      />
      <DialogoMotivo
        titulo="Conceder acesso ao sistema"
        aberto={dialogo === 'conceder'}
        aoFechar={() => setDialogo('')}
        semMotivo
        botao="Conceder acesso"
        descricao={
          <p>
            {f.usuario_id
              ? 'A conta anterior será reativada com a mesma senha.'
              : 'Será enviado um convite para o funcionário criar a senha. Ajuste as permissões depois de conceder.'}
          </p>
        }
        campos={!f.usuario_id && <Campo nome="email" rotulo="E-mail" tipo="email" obrigatorio largo valor={f.email} />}
        aoConfirmar={async (d) => {
          const r = await api.post<Funcionario>(`/funcionarios/${f.id}/acesso/conceder`, d)
          if (r.convite) setConvite(r.convite)
          recarregar('Acesso concedido.')
          return true
        }}
      />
    </>
  )
}
