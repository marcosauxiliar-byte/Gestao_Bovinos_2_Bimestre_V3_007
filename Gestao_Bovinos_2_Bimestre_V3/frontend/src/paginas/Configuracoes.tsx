// Configurações: conta (senha), dados da propriedade (gerente) e convites (gerente).
import { api } from '../api/cliente'
import type { Convite, Lista, PermissaoCatalogo } from '../api/tipos'
import { Cabecalho, Campo, Formulario, Mensagens, Painel, Selo, Tabela, useAcao, useDados } from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { dadosDoFormulario, dataHora } from '../util/formato'

const TOM_CONVITE = { PENDENTE: 'amarelo', USADO: 'verde', CANCELADO: 'cinza', EXPIRADO: 'vermelho' } as const

export default function Configuracoes() {
  const { sessao, gerente, recarregar } = useSessao()
  const catalogo = useDados(gerente ? null : () => api.get<Lista<PermissaoCatalogo>>('/permissoes').then((r) => r.itens), [])
  const minhas = new Set(sessao?.permissoes ?? [])
  const senha = useAcao()
  const fazenda = useAcao()
  const convites = useDados(gerente ? () => api.get<Lista<Convite>>('/convites').then((r) => r.itens) : null, [])

  return (
    <>
      <Cabecalho titulo="Configurações" descricao="Sua conta e os dados da propriedade." />

      <Painel titulo="Minha conta">
        <dl className="ficha">
          <div><dt>Nome</dt><dd>{sessao?.usuario.nome}</dd></div>
          <div><dt>E-mail</dt><dd>{sessao?.usuario.email}</dd></div>
          <div><dt>Perfil</dt><dd>{gerente ? 'Gerente' : 'Funcionário'}</dd></div>
          <div><dt>Propriedade</dt><dd>{sessao?.fazenda.nome}</dd></div>
        </dl>
        <h3 className="subtitulo">Alterar senha</h3>
        <Formulario
          botao="Alterar senha"
          ocupado={senha.ocupado}
          erro={senha.erro}
          sucesso={senha.sucesso}
          aoEnviar={async (form) => {
            const d = dadosDoFormulario(form)
            if (d.nova_senha !== d.confirmacao) return senha.setErro('A confirmação da nova senha não confere.')
            const ok = await senha.executar(
              () => api.post('/auth/senha', { senha_atual: d.senha_atual, nova_senha: d.nova_senha }),
              'Senha alterada. As outras sessões abertas foram encerradas.',
            )
            if (ok) form.reset()
          }}
        >
          <Campo nome="senha_atual" rotulo="Senha atual" tipo="password" obrigatorio autoComplete="current-password" />
          <Campo nome="nova_senha" rotulo="Nova senha" tipo="password" obrigatorio autoComplete="new-password" ajuda="Mínimo de 8 caracteres." />
          <Campo nome="confirmacao" rotulo="Confirme a nova senha" tipo="password" obrigatorio autoComplete="new-password" />
        </Formulario>
      </Painel>

      {!gerente && (
        <Painel titulo="Minhas permissões">
          <p className="texto-secundario">
            Definidas pelo gerente. Se precisar de outra permissão, solicite a ele.
          </p>
          <ul className="lista-permissoes">
            {(catalogo.dados ?? [])
              .filter((p) => minhas.has(p.codigo))
              .map((p) => (
                <li key={p.codigo}>
                  <Selo tom="verde">{p.modulo}</Selo> {p.descricao}
                </li>
              ))}
          </ul>
        </Painel>
      )}

      {gerente && (
        <Painel titulo="Propriedade">
          <Formulario
            botao="Salvar nome"
            ocupado={fazenda.ocupado}
            erro={fazenda.erro}
            sucesso={fazenda.sucesso}
            aoEnviar={async (form) => {
              if (await fazenda.executar(() => api.patch('/fazenda', dadosDoFormulario(form)), 'Dados da propriedade atualizados.'))
                await recarregar()
            }}
          >
            <Campo nome="nome" rotulo="Nome da fazenda" obrigatorio maxLength={100} valor={sessao?.fazenda.nome} />
          </Formulario>
        </Painel>
      )}

      {gerente && (
        <Painel titulo="Convites de acesso">
          <Mensagens erro={convites.erro} />
          <Tabela
            itens={convites.dados ?? []}
            vazio="Nenhum convite emitido."
            colunas={[
              { titulo: 'Funcionário', valor: (c) => c.funcionario_nome ?? '—' },
              { titulo: 'E-mail', valor: (c) => c.email },
              { titulo: 'Emitido em', valor: (c) => dataHora(c.criado_em) },
              { titulo: 'Expira em', valor: (c) => dataHora(c.expira_em) },
              { titulo: 'Situação', valor: (c) => <Selo tom={TOM_CONVITE[c.situacao]}>{c.situacao.toLowerCase()}</Selo> },
            ]}
          />
        </Painel>
      )}
    </>
  )
}
