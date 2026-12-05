"""Cadastro do fazendeiro, aceite de convite, login, sessão e senha."""
from __future__ import annotations

from .. import tempo
from ..config import Configuracao
from ..erros import ErroAutenticacao, ErroConflito, ErroMuitasTentativas, ErroValidacao
from ..modelos import Contexto
from ..repositorios import (RepositorioAuditoria, RepositorioConvites, RepositorioFazendas, RepositorioFuncionarios,
                            RepositorioPermissoes, RepositorioSessoes, RepositorioUsuarios)
from ..seguranca import GerenciadorSenhas, novo_token, resumo
from ..validacao import Email, Esquema, Senha, Texto
from .base import Servico

ESQ_CADASTRO = Esquema({
    'nome': Texto('Nome', obrigatorio=True, maximo=100),
    'fazenda': Texto('Fazenda', obrigatorio=True, maximo=100),
    'email': Email(obrigatorio=True),
    'senha': Senha(),
})
ESQ_ACEITE = Esquema({
    'nome': Texto('Nome', obrigatorio=True, maximo=100),
    'email': Email(obrigatorio=True),
    'senha': Senha(),
    'codigo': Texto('Código de convite', obrigatorio=True, maximo=100),
})
ESQ_LOGIN = Esquema({
    'email': Texto('E-mail', obrigatorio=True, maximo=254),
    'senha': Senha(minimo=1),
})
ESQ_SENHA = Esquema({
    'senha_atual': Senha('Senha atual', minimo=1),
    'nova_senha': Senha('Nova senha'),
})

MSG_CREDENCIAIS = 'E-mail ou senha inválidos'
MSG_SESSAO = 'Sessão inválida ou expirada. Entre novamente.'


class LimitadorLogin:
    """Limita falhas de login por e-mail e por IP numa janela de tempo.

    Usa os registros LOGIN_FALHOU da auditoria (persistentes e compartilhados
    entre processos), em vez de memória local.
    """

    def __init__(self, banco, config: Configuracao):
        self.banco, self.config = banco, config

    def verificar(self, email: str, ip: str | None) -> None:
        c = self.config
        desde = tempo.utc_daqui(minutos=-c.login_janela_minutos)
        with self.banco.leitura() as con:
            aud = RepositorioAuditoria(con)
            excedeu = aud.falhas_login(desde, email=email) >= c.login_max_falhas_email
            if not excedeu and ip:
                excedeu = aud.falhas_login(desde, ip=ip) >= c.login_max_falhas_ip
        if excedeu:
            raise ErroMuitasTentativas(
                f'Muitas tentativas de login sem sucesso. Aguarde {c.login_janela_minutos} minutos e tente novamente.',
                c.login_janela_minutos * 60)


class ServicoAutenticacao(Servico):
    def __init__(self, banco, config: Configuracao, senhas: GerenciadorSenhas):
        super().__init__(banco)
        self.config = config
        self.senhas = senhas
        self.limitador = LimitadorLogin(banco, config)

    # ---------------------------------------------------------------- cadastro
    def cadastrar_fazendeiro(self, dados, ip=None) -> dict:
        d = ESQ_CADASTRO.validar(dados)
        senha_hash = self.senhas.gerar(d['senha'])           # fora da transação
        with self.banco.transacao() as con:
            usuarios = RepositorioUsuarios(con)
            if usuarios.email_existe(d['email']):
                raise ErroConflito('E-mail já cadastrado')
            fazenda_id = RepositorioFazendas(con).inserir(d['fazenda'])
            usuario_id = usuarios.inserir(fazenda_id, d['email'], d['nome'], senha_hash, 'gerente')
            # O fazendeiro também é um funcionário da propriedade (pode receber atividades).
            funcionario_id = RepositorioFuncionarios(con).inserir(fazenda_id, usuario_id, {
                'nome': d['nome'], 'funcao': 'Gerente', 'tipo_vinculo': 'Proprietário', 'email': d['email'],
                'data_inicio': tempo.hoje().isoformat(), 'acesso_sistema': 1, 'usuario_id': usuario_id})
        return {'fazenda_id': fazenda_id, 'usuario_id': usuario_id, 'funcionario_id': funcionario_id}

    def aceitar_convite(self, dados, ip=None) -> dict:
        d = ESQ_ACEITE.validar(dados)
        senha_hash = self.senhas.gerar(d['senha'])
        with self.banco.transacao() as con:
            convites, usuarios = RepositorioConvites(con), RepositorioUsuarios(con)
            convite = convites.valido(resumo(d['codigo']), d['email'])
            if convite is None:
                raise ErroValidacao('Convite inválido ou expirado')
            if not RepositorioFazendas(con).obter(convite['fazenda_id'])['ativo']:
                raise ErroConflito('A fazenda deste convite está inativa')
            if usuarios.email_existe(d['email']):
                raise ErroConflito('E-mail já cadastrado')
            funcionarios = RepositorioFuncionarios(con)
            funcionario = (funcionarios.obter(convite['fazenda_id'], convite['funcionario_id'])
                           if convite['funcionario_id'] else None)
            if convite['funcionario_id'] and (funcionario is None or not funcionario['ativo']
                                              or not funcionario['acesso_sistema'] or funcionario['usuario_id']):
                raise ErroValidacao('Convite inválido ou expirado')
            usuario_id = usuarios.inserir(convite['fazenda_id'], d['email'], d['nome'], senha_hash,
                                          convite['perfil'], criado_por=convite['criado_por'])
            if funcionario is None:      # convite legado (V3) sem cadastro de funcionário
                funcionario_id = funcionarios.inserir(convite['fazenda_id'], convite['criado_por'], {
                    'nome': d['nome'], 'funcao': 'Não informada', 'tipo_vinculo': 'Outro', 'email': d['email'],
                    'data_inicio': tempo.hoje().isoformat(), 'acesso_sistema': 1, 'usuario_id': usuario_id})
            else:
                funcionario_id = funcionario['id']
                funcionarios.atualizar(convite['fazenda_id'], funcionario_id, usuario_id, {'usuario_id': usuario_id})
            convites.marcar_usado(convite['id'], usuario_id)
        return {'usuario_id': usuario_id, 'funcionario_id': funcionario_id}

    # ---------------------------------------------------------------- sessão
    def login(self, dados, ip=None) -> dict:
        d = ESQ_LOGIN.validar(dados)
        email = d['email'].lower()
        self.limitador.verificar(email, ip)
        with self.banco.leitura() as con:
            usuario = RepositorioUsuarios(con).por_email(email)
        if usuario is None:
            self.senhas.simular_verificacao(d['senha'])
            ok = False
        else:
            ok = self.senhas.verificar(d['senha'], usuario['senha_hash'])   # fora da transação
        if not ok:
            with self.banco.transacao() as con:
                RepositorioAuditoria(con).registrar(
                    'LOGIN_FALHOU', 'usuarios', email, fazenda_id=usuario and usuario['fazenda_id'],
                    usuario_id=usuario and usuario['id'], ip=ip)
            raise ErroAutenticacao(MSG_CREDENCIAIS)
        if not usuario['ativo']:
            raise ErroAutenticacao('Usuário inativo. Procure o gerente da fazenda.')
        if not usuario['fazenda_ativa'] and usuario['perfil'] != 'gerente':
            raise ErroAutenticacao('Fazenda inativa. Procure o gerente da fazenda.')
        token = novo_token()
        expira_em = tempo.utc_daqui(horas=self.config.sessao_horas)
        with self.banco.transacao() as con:
            RepositorioSessoes(con).criar(resumo(token), usuario['id'], expira_em)
            RepositorioUsuarios(con).registrar_login(usuario['id'])
            RepositorioAuditoria(con).registrar('LOGIN', 'usuarios', usuario['id'], fazenda_id=usuario['fazenda_id'],
                                                usuario_id=usuario['id'], ip=ip)
        return {'token': token, 'expira_em': expira_em,
                'usuario': {'nome': usuario['nome'], 'email': usuario['email'], 'perfil': usuario['perfil']}}

    def autenticar(self, token: str | None, ip=None) -> Contexto:
        if not token or len(token) > 200:
            raise ErroAutenticacao(MSG_SESSAO)
        token_hash = resumo(token)
        with self.banco.leitura() as con:
            s = RepositorioSessoes(con).obter_valida(token_hash)
            if s is None or (not s['fazenda_ativa'] and s['perfil'] != 'gerente'):
                raise ErroAutenticacao(MSG_SESSAO)
            permissoes = RepositorioPermissoes(con).efetivas(s['funcionario_id'], s['perfil'])
        return Contexto(usuario_id=s['usuario_id'], fazenda_id=s['fazenda_id'], fazenda_nome=s['fazenda_nome'],
                        fazenda_ativa=bool(s['fazenda_ativa']), nome=s['nome'], email=s['email'], perfil=s['perfil'],
                        permissoes=frozenset(permissoes), token_hash=token_hash, ip=ip,
                        funcionario_id=s['funcionario_id'])

    def logout(self, ctx: Contexto) -> dict:
        with self.banco.transacao() as con:
            RepositorioSessoes(con).revogar(ctx.token_hash, 'LOGOUT')
            RepositorioAuditoria(con).registrar('LOGOUT', 'usuarios', ctx.usuario_id, fazenda_id=ctx.fazenda_id,
                                                usuario_id=ctx.usuario_id, ip=ctx.ip)
        return {}

    def sessao(self, ctx: Contexto) -> dict:
        return {'usuario': {'id': ctx.usuario_id, 'nome': ctx.nome, 'email': ctx.email, 'perfil': ctx.perfil,
                            'funcionario_id': ctx.funcionario_id},
                'fazenda': {'id': ctx.fazenda_id, 'nome': ctx.fazenda_nome, 'ativo': ctx.fazenda_ativa},
                'permissoes': sorted(ctx.permissoes)}

    def alterar_senha(self, ctx: Contexto, dados) -> dict:
        d = ESQ_SENHA.validar(dados)
        with self.banco.leitura() as con:
            atual = RepositorioUsuarios(con).senha_hash(ctx.usuario_id)
        if not self.senhas.verificar(d['senha_atual'], atual):
            raise ErroValidacao('Senha atual incorreta')
        novo_hash = self.senhas.gerar(d['nova_senha'])
        with self.banco.transacao() as con:
            RepositorioUsuarios(con).alterar_senha(ctx.usuario_id, novo_hash)
            RepositorioSessoes(con).revogar_do_usuario(ctx.usuario_id, 'SENHA_ALTERADA', exceto=ctx.token_hash)
        return {}
