"""Fazenda, funcionários (com acesso opcional), convites e permissões individuais.

Etapa 3: o CADASTRO do funcionário é separado da CONTA de acesso.
  * acesso_sistema = Não ... sem e-mail obrigatório, sem senha, sem convite; o
                             funcionário recebe e executa atividades.
  * acesso_sistema = Sim ... e-mail obrigatório; convite para criar a senha;
                             permissões individuais; conta vinculada no aceite.
O gerente concede ou revoga o acesso a qualquer momento sem inativar o
funcionário. Revogar o acesso inativa a conta e encerra as sessões (trigger).
"""
from __future__ import annotations

import logging
import re

from .. import tempo
from ..config import Configuracao
from ..email import EnviadorEmail
from ..erros import ErroConflito, ErroNaoEncontrado, ErroServicoExterno, ErroValidacao
from ..modelos import TIPOS_VINCULO, Contexto, booleanos
from ..repositorios import (RepositorioConvites, RepositorioFazendas, RepositorioFuncionarios, RepositorioPermissoes,
                            RepositorioUsuarios)
from ..seguranca import novo_codigo_convite, resumo
from ..validacao import MOTIVO, Booleano, Campo, Data, Email, Escolha, Esquema, Mapa, Texto
from .base import Servico
from .notificacoes import notificar_permissoes

log = logging.getLogger('gestao.equipe')


class Cpf(Campo):
    """CPF opcional: aceita com ou sem pontuação; grava só os 11 dígitos e confere os dígitos verificadores."""

    def limpar(self, valor):
        if not isinstance(valor, str):
            raise self.erro('deve ser um texto')
        digitos = re.sub(r'[.\-\s]', '', valor)
        if not re.fullmatch(r'\d{11}', digitos) or len(set(digitos)) == 1:
            raise self.erro('inválido')
        for n in (9, 10):
            soma = sum(int(digitos[i]) * (n + 1 - i) for i in range(n))
            if (soma * 10 % 11) % 10 != int(digitos[n]):
                raise self.erro('inválido')
        return digitos


class Telefone(Campo):
    def limpar(self, valor):
        if not isinstance(valor, str):
            raise self.erro('deve ser um texto')
        valor = valor.strip()
        if not re.fullmatch(r'[0-9()+\-\s]{8,20}', valor) or len(re.sub(r'\D', '', valor)) < 8:
            raise self.erro('inválido (use somente números, espaços, parênteses, + e -)')
        return valor


_CAMPOS_FUNCIONARIO = {
    'nome': Texto('Nome', obrigatorio=True, maximo=100),
    'funcao': Texto('Função', obrigatorio=True, maximo=60),
    'tipo_vinculo': Escolha('Tipo de vínculo', TIPOS_VINCULO, obrigatorio=True),
    'telefone': Telefone('Telefone'),
    'cpf': Cpf('CPF'),
    'email': Email(),
    'data_inicio': Data('Data de início', obrigatorio=True),
    'data_encerramento': Data('Data de encerramento'),
    'observacoes': Texto('Observações', maximo=500, multilinha=True),
}
_PROIBIDOS_FUNCIONARIO = {
    'usuario_id': 'A conta de acesso é vinculada pelo aceite do convite',
    'ativo': 'Use as operações de inativar e reativar',
    'id': 'Campo não permitido nesta operação: id', 'fazenda_id': 'Campo não permitido nesta operação: fazenda_id',
}
ESQ_FUNCIONARIO = Esquema({**_CAMPOS_FUNCIONARIO, 'acesso_sistema': Booleano('Acesso ao sistema'),
                           'permissoes': Mapa('Permissões')}, _PROIBIDOS_FUNCIONARIO)
ESQ_EDITAR_FUNCIONARIO = Esquema(_CAMPOS_FUNCIONARIO, {
    **_PROIBIDOS_FUNCIONARIO,
    'acesso_sistema': 'Use as operações de conceder ou revogar acesso',
    'permissoes': 'Use a tela de permissões do funcionário'})
ESQ_CONCEDER = Esquema({'email': Email(), 'permissoes': Mapa('Permissões')})
ESQ_INATIVAR_FUNC = Esquema({'motivo': Texto('Motivo', obrigatorio=True, minimo=3, maximo=300),
                             'data_encerramento': Data('Data de encerramento', nao_futura=True)})
ESQ_FAZENDA = Esquema({'nome': Texto('Nome da fazenda', obrigatorio=True, maximo=100)})
ESQ_CONVITE = Esquema({'email': Email(), 'funcionario_id': Texto('Funcionário', maximo=64)})
ESQ_PERMISSOES = Esquema({'permissoes': Mapa('Permissões', obrigatorio=True)})

# Campos visíveis para quem só distribui atividades (sem dados pessoais).
_CAMPOS_RESUMO = ('id', 'nome', 'funcao', 'tipo_vinculo', 'ativo', 'acesso_sistema')


def _resposta(f: dict | None) -> dict | None:
    f = booleanos(f, 'ativo', 'acesso_sistema', 'conta_ativa')
    if f is not None:
        f['gerente'] = f.get('perfil') == 'gerente'
        if f['acesso_sistema']:
            f['situacao_acesso'] = 'ATIVO' if f.get('conta_ativa') else (
                'CONVITE_EXPIRADO' if f.get('convite_situacao') == 'EXPIRADO' else
                'CONVITE_PENDENTE' if f.get('convite_situacao') == 'PENDENTE' else 'SEM_CONVITE')
        else:
            f['situacao_acesso'] = 'SEM_ACESSO'
    return f


class ServicoEquipe(Servico):
    def __init__(self, banco, config: Configuracao, enviador: EnviadorEmail | None):
        super().__init__(banco)
        self.config = config
        self.enviador = enviador

    # ================================================================ fazenda
    def obter_fazenda(self, ctx: Contexto) -> dict:
        with self.banco.leitura() as con:
            return booleanos(RepositorioFazendas(con).obter(ctx.fazenda_id), 'ativo')

    def alterar_fazenda(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'fazenda.gerenciar')
        d = ESQ_FAZENDA.validar(dados)
        with self.banco.transacao() as con:
            RepositorioFazendas(con).atualizar_nome(ctx.fazenda_id, d['nome'], ctx.usuario_id)
        return self.obter_fazenda(ctx)

    def inativar_fazenda(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'fazenda.gerenciar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            RepositorioFazendas(con).definir_ativo(ctx.fazenda_id, False, ctx.usuario_id, d['motivo'])
        return self.obter_fazenda(ctx)

    def reativar_fazenda(self, ctx: Contexto, dados) -> dict:
        ctx.exigir('fazenda.gerenciar')
        Esquema({}).validar(dados)
        if ctx.fazenda_ativa:
            raise ErroConflito('A fazenda já está ativa')
        with self.banco.transacao() as con:
            RepositorioFazendas(con).definir_ativo(ctx.fazenda_id, True, ctx.usuario_id)
        return self.obter_fazenda(ctx)

    # ================================================================ funcionários
    def listar_funcionarios(self, ctx: Contexto, ativo=None) -> list[dict]:
        completo = ctx.pode('equipe.gerenciar')
        if not completo:
            ctx.exigir_algum('atividades.cadastrar', 'atividades.consultar')
        with self.banco.leitura() as con:
            itens = [_resposta(f) for f in RepositorioFuncionarios(con).listar(ctx.fazenda_id, ativo)]
        if completo:
            return itens
        return [{k: f[k] for k in _CAMPOS_RESUMO} for f in itens]

    def obter_funcionario(self, ctx: Contexto, funcionario_id) -> dict:
        if funcionario_id != ctx.funcionario_id:
            ctx.exigir('equipe.gerenciar')
        with self.banco.leitura() as con:
            f = _resposta(RepositorioFuncionarios(con).exigir(ctx.fazenda_id, funcionario_id))
            f['permissoes'] = self._permissoes(con, f)
            return f

    def criar_funcionario(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        d = ESQ_FUNCIONARIO.validar(dados)
        acesso = bool(d.pop('acesso_sistema', False))
        permissoes = d.pop('permissoes', None)
        if acesso and not d.get('email'):
            raise ErroValidacao('Informe o e-mail para conceder acesso ao sistema')
        if permissoes and not acesso:
            raise ErroValidacao('Permissões só se aplicam a funcionários com acesso ao sistema')
        self._validar_datas(d)
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            self._validar_unicos(repo, ctx, d)
            fid = repo.inserir(ctx.fazenda_id, ctx.usuario_id, {**d, 'acesso_sistema': int(acesso)})
            if permissoes:
                self._gravar_permissoes(con, ctx, fid, permissoes)
            convite = self._criar_convite(con, ctx, fid, d['email']) if acesso else None
        resposta = self.obter_funcionario(ctx, fid)
        if convite:
            resposta['convite'] = self._entregar_convite(ctx, convite, lancar=False)
        return resposta

    def editar_funcionario(self, ctx: Contexto, funcionario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        d = ESQ_EDITAR_FUNCIONARIO.validar(dados, parcial=True)
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            atual = repo.exigir(ctx.fazenda_id, funcionario_id)
            if not atual['ativo']:
                raise ErroConflito('Cadastro inativo: reative o funcionário antes de editar')
            self._validar_datas({**atual, **d})
            mudancas = {k: v for k, v in d.items() if v != atual[k]}
            if 'email' in mudancas:
                if atual['usuario_id']:
                    raise ErroConflito('O e-mail de uma conta de acesso já criada não pode ser alterado')
                if atual['acesso_sistema'] and not mudancas['email']:
                    raise ErroValidacao('Funcionário com acesso ao sistema precisa de e-mail')
            self._validar_unicos(repo, ctx, mudancas, ignorar_id=funcionario_id)
            if mudancas:
                repo.atualizar(ctx.fazenda_id, funcionario_id, ctx.usuario_id, mudancas)
                if 'email' in mudancas:   # convite enviado ao e-mail antigo deixa de valer
                    RepositorioConvites(con).cancelar_do_funcionario(funcionario_id, ctx.usuario_id)
        return self.obter_funcionario(ctx, funcionario_id)

    def inativar_funcionario(self, ctx: Contexto, funcionario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        d = ESQ_INATIVAR_FUNC.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            f = repo.exigir(ctx.fazenda_id, funcionario_id)
            if funcionario_id == ctx.funcionario_id:
                raise ErroConflito('Não é possível inativar o próprio cadastro')
            if not f['ativo']:
                raise ErroConflito('O funcionário já está inativo')
            if f['usuario_id'] and f['conta_ativa']:
                RepositorioUsuarios(con).definir_ativo(ctx.fazenda_id, f['usuario_id'], False, ctx.usuario_id,
                                                       f'Funcionário inativado: {d["motivo"]}')
            # acesso_sistema = 0 junto: o trigger cancela convites e a conta fica inativa (sessões revogadas).
            repo.inativar(ctx.fazenda_id, funcionario_id, ctx.usuario_id, d['motivo'],
                          d.get('data_encerramento') or tempo.hoje().isoformat())
        return self.obter_funcionario(ctx, funcionario_id)

    def reativar_funcionario(self, ctx: Contexto, funcionario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            f = repo.exigir(ctx.fazenda_id, funcionario_id)
            if f['ativo']:
                raise ErroConflito('O funcionário já está ativo')
            # O acesso NÃO volta automaticamente: o gerente decide se concede novamente.
            repo.reativar(ctx.fazenda_id, funcionario_id, ctx.usuario_id)
        return self.obter_funcionario(ctx, funcionario_id)

    # ---------------------------------------------------------------- acesso ao sistema
    def conceder_acesso(self, ctx: Contexto, funcionario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        d = ESQ_CONCEDER.validar(dados)
        convite = None
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            f = repo.exigir(ctx.fazenda_id, funcionario_id)
            if not f['ativo']:
                raise ErroConflito('Funcionário inativo: reative o cadastro antes de conceder acesso')
            if f['acesso_sistema']:
                raise ErroConflito('O funcionário já possui acesso ao sistema')
            if f['usuario_id']:
                # Conta já existente (acesso revogado antes): reativa a mesma conta e a mesma senha.
                if d.get('email') and d['email'] != f['email']:
                    raise ErroConflito('O e-mail de uma conta de acesso já criada não pode ser alterado')
                repo.atualizar(ctx.fazenda_id, funcionario_id, ctx.usuario_id, {'acesso_sistema': 1})
                RepositorioUsuarios(con).definir_ativo(ctx.fazenda_id, f['usuario_id'], True, ctx.usuario_id)
            else:
                email = d.get('email') or f['email']
                if not email:
                    raise ErroValidacao('Informe o e-mail para conceder acesso ao sistema')
                if repo.email_em_uso(email, ignorar_id=funcionario_id):
                    raise ErroConflito('E-mail já cadastrado')
                repo.atualizar(ctx.fazenda_id, funcionario_id, ctx.usuario_id, {'acesso_sistema': 1, 'email': email})
                convite = self._criar_convite(con, ctx, funcionario_id, email)
            if d.get('permissoes'):
                self._gravar_permissoes(con, ctx, funcionario_id, d['permissoes'])
        resposta = self.obter_funcionario(ctx, funcionario_id)
        if convite:
            resposta['convite'] = self._entregar_convite(ctx, convite, lancar=False)
        return resposta

    def revogar_acesso(self, ctx: Contexto, funcionario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            f = repo.exigir(ctx.fazenda_id, funcionario_id)
            if funcionario_id == ctx.funcionario_id:
                raise ErroConflito('Não é possível revogar o próprio acesso')
            if not f['acesso_sistema']:
                raise ErroConflito('O funcionário não possui acesso ao sistema')
            if f['usuario_id'] and f['conta_ativa']:
                RepositorioUsuarios(con).definir_ativo(ctx.fazenda_id, f['usuario_id'], False, ctx.usuario_id,
                                                       f'Acesso revogado: {d["motivo"]}')
            # O trigger tr_funcionarios_revogar_acesso cancela convites pendentes; a inativação
            # da conta (acima) encerra as sessões abertas (tr_usuarios_revogar_sessoes).
            repo.atualizar(ctx.fazenda_id, funcionario_id, ctx.usuario_id, {'acesso_sistema': 0})
        return self.obter_funcionario(ctx, funcionario_id)

    # ---------------------------------------------------------------- convites
    def reenviar_convite(self, ctx: Contexto, funcionario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            f = RepositorioFuncionarios(con).exigir(ctx.fazenda_id, funcionario_id)
            if not f['ativo'] or not f['acesso_sistema']:
                raise ErroConflito('Conceda o acesso ao sistema antes de enviar o convite')
            if f['usuario_id']:
                raise ErroConflito('O funcionário já criou a conta de acesso')
            convite = self._criar_convite(con, ctx, funcionario_id, f['email'])
        return self._entregar_convite(ctx, convite, lancar=True)

    def convidar(self, ctx: Contexto, dados) -> dict:
        """Convite por e-mail (compatível com a Etapa 2 e com a V3).

        Com funcionario_id: reenvia o convite desse funcionário. Só com e-mail:
        usa o funcionário com esse e-mail ou cria um cadastro mínimo com acesso.
        """
        self._escrita(ctx, 'equipe.gerenciar')
        d = ESQ_CONVITE.validar(dados)
        if d.get('funcionario_id'):
            return self.reenviar_convite(ctx, d['funcionario_id'], {})
        if not d.get('email'):
            raise ErroValidacao('Informe o funcionário ou o e-mail do convite')
        with self.banco.transacao() as con:
            repo = RepositorioFuncionarios(con)
            existente = next((f for f in repo.listar(ctx.fazenda_id) if f['email'] == d['email'] and f['ativo']), None)
            if existente is None:
                if repo.email_em_uso(d['email']):
                    raise ErroConflito('E-mail já cadastrado')
                fid = repo.inserir(ctx.fazenda_id, ctx.usuario_id, {
                    'nome': d['email'].split('@')[0], 'funcao': 'Não informada', 'tipo_vinculo': 'Outro',
                    'email': d['email'], 'data_inicio': tempo.hoje().isoformat(), 'acesso_sistema': 1})
            else:
                fid = existente['id']
                if existente['usuario_id']:
                    raise ErroConflito('E-mail já cadastrado')
                if not existente['acesso_sistema']:
                    repo.atualizar(ctx.fazenda_id, fid, ctx.usuario_id, {'acesso_sistema': 1})
            convite = self._criar_convite(con, ctx, fid, d['email'])
        return self._entregar_convite(ctx, convite, lancar=True)

    def listar_convites(self, ctx: Contexto) -> list[dict]:
        ctx.exigir('equipe.gerenciar')
        with self.banco.leitura() as con:
            return RepositorioConvites(con).listar(ctx.fazenda_id)

    def cancelar_convite(self, ctx: Contexto, convite_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioConvites(con)
            c = repo.obter(ctx.fazenda_id, convite_id)
            if c is None:
                raise ErroNaoEncontrado('Convite não encontrado')
            if c['usado_em'] or c['cancelado_em']:
                raise ErroConflito('O convite já foi utilizado ou cancelado')
            repo.cancelar(convite_id, ctx.usuario_id)
        return {'id': convite_id, 'situacao': 'CANCELADO'}

    def _criar_convite(self, con, ctx: Contexto, funcionario_id, email) -> dict:
        codigo = novo_codigo_convite()
        expira_em = tempo.utc_daqui(horas=self.config.convite_horas)
        convites = RepositorioConvites(con)
        convites.cancelar_do_funcionario(funcionario_id, ctx.usuario_id)       # vale só o mais recente
        convites.cancelar_pendentes(ctx.fazenda_id, email, ctx.usuario_id)
        cid = convites.criar(ctx.fazenda_id, resumo(codigo), email, ctx.usuario_id, expira_em, funcionario_id)
        return {'id': cid, 'email': email, 'expira_em': expira_em, 'codigo': codigo}

    def _entregar_convite(self, ctx: Contexto, convite: dict, lancar: bool) -> dict:
        """Envia o convite FORA da transação. Sem SMTP configurado, devolve o código ao gerente
        (entrega manual). Falha de envio cancela o convite."""
        base = {'id': convite['id'], 'email': convite['email'], 'expira_em': convite['expira_em']}
        if self.enviador is None:
            return {**base, 'envio': 'MANUAL', 'codigo': convite['codigo'],
                    'mensagem': 'SMTP não configurado: entregue o código ao funcionário para que ele crie a senha '
                                'na tela "Entrar com convite".'}
        corpo = (f'Você foi convidado(a) para a fazenda {ctx.fazenda_nome} no sistema Gestão de Bovinos.\n\n'
                 f'Código de convite: {convite["codigo"]}\nValidade: {self.config.convite_horas} horas.\n'
                 f'{self.config.url_publica}')
        try:
            self.enviador.enviar(convite['email'], 'Convite Gestão de Bovinos', corpo)
        except Exception as exc:  # noqa: BLE001 — qualquer falha de envio invalida o convite
            log.warning('Falha ao enviar convite: %s', type(exc).__name__)
            with self.banco.transacao() as con:
                RepositorioConvites(con).cancelar(convite['id'], ctx.usuario_id)
            msg = 'Não foi possível enviar o e-mail do convite. Verifique a configuração de SMTP.'
            if lancar:
                raise ErroServicoExterno(msg)
            return {**base, 'envio': 'FALHOU', 'mensagem': msg + ' Use "Reenviar convite" depois de corrigir.'}
        return {**base, 'envio': 'EMAIL', 'mensagem': f'Convite enviado para {convite["email"]}.'}

    # ---------------------------------------------------------------- validações
    @staticmethod
    def _validar_datas(d: dict) -> None:
        if d.get('data_encerramento') and d.get('data_inicio') and d['data_encerramento'] < d['data_inicio']:
            raise ErroValidacao('A data de encerramento não pode ser anterior à data de início')

    @staticmethod
    def _validar_unicos(repo: RepositorioFuncionarios, ctx: Contexto, d: dict, ignorar_id=None) -> None:
        if d.get('cpf') and repo.cpf_em_uso(ctx.fazenda_id, d['cpf'], ignorar_id):
            raise ErroConflito('CPF já cadastrado nesta propriedade')
        if d.get('email') and repo.email_em_uso(d['email'], ignorar_id):
            raise ErroConflito('E-mail já cadastrado')

    # ================================================================ usuários (compatibilidade da Etapa 2)
    def listar_usuarios(self, ctx: Contexto) -> list[dict]:
        ctx.exigir('painel.consultar')
        with self.banco.leitura() as con:
            usuarios = RepositorioUsuarios(con).listar(ctx.fazenda_id, somente_ativos=not ctx.pode('equipe.gerenciar'))
        return [booleanos(u, 'ativo') for u in usuarios]

    def _funcionario_do_usuario(self, ctx: Contexto, usuario_id) -> dict:
        with self.banco.leitura() as con:
            RepositorioUsuarios(con).exigir(ctx.fazenda_id, usuario_id)
            f = RepositorioFuncionarios(con).por_usuario(usuario_id)
        if f is None:
            raise ErroNaoEncontrado('Usuário sem cadastro de funcionário')
        return f

    def inativar_usuario(self, ctx: Contexto, usuario_id, dados) -> dict:
        """Inativar a conta = revogar o acesso do funcionário (o cadastro continua ativo)."""
        self._escrita(ctx, 'equipe.gerenciar')
        MOTIVO.validar(dados)
        if usuario_id == ctx.usuario_id:
            raise ErroConflito('Não é possível inativar o próprio usuário')
        f = self._funcionario_do_usuario(ctx, usuario_id)
        if not f['conta_ativa']:
            raise ErroConflito('O usuário já está inativo')
        self.revogar_acesso(ctx, f['id'], dados)
        with self.banco.leitura() as con:
            return booleanos(RepositorioUsuarios(con).obter(ctx.fazenda_id, usuario_id), 'ativo')

    def reativar_usuario(self, ctx: Contexto, usuario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        Esquema({}).validar(dados)
        f = self._funcionario_do_usuario(ctx, usuario_id)
        if f['conta_ativa']:
            raise ErroConflito('O usuário já está ativo')
        self.conceder_acesso(ctx, f['id'], {})
        with self.banco.leitura() as con:
            return booleanos(RepositorioUsuarios(con).obter(ctx.fazenda_id, usuario_id), 'ativo')

    # ================================================================ permissões
    def catalogo_permissoes(self, ctx: Contexto) -> list[dict]:
        with self.banco.leitura() as con:
            return [booleanos(p, 'delegavel', 'padrao') for p in RepositorioPermissoes(con).catalogo()]

    @staticmethod
    def _permissoes(con, f: dict) -> dict:
        repo = RepositorioPermissoes(con)
        perfil = f.get('perfil') or 'funcionario'
        return {'perfil': perfil, 'padrao_do_perfil': sorted(repo.padrao(perfil)),
                'especificas': repo.especificas(f['id']), 'efetivas': sorted(repo.efetivas(f['id'], perfil))}

    def permissoes_funcionario(self, ctx: Contexto, funcionario_id) -> dict:
        if funcionario_id != ctx.funcionario_id:
            ctx.exigir('equipe.gerenciar')
        with self.banco.leitura() as con:
            f = RepositorioFuncionarios(con).exigir(ctx.fazenda_id, funcionario_id)
            return {'funcionario_id': funcionario_id, 'usuario_id': f['usuario_id'], **self._permissoes(con, f)}

    def definir_permissoes_funcionario(self, ctx: Contexto, funcionario_id, dados) -> dict:
        """Concede (true) ou retira (false) permissões individuais (menor privilégio)."""
        self._escrita(ctx, 'equipe.gerenciar')
        d = ESQ_PERMISSOES.validar(dados)
        with self.banco.transacao() as con:
            f = RepositorioFuncionarios(con).exigir(ctx.fazenda_id, funcionario_id)
            mudancas = self._gravar_permissoes(con, ctx, funcionario_id, d['permissoes'], f)
            if mudancas:
                notificar_permissoes(con, ctx, f, mudancas)
        return self.permissoes_funcionario(ctx, funcionario_id)

    def _gravar_permissoes(self, con, ctx: Contexto, funcionario_id, escolhas: dict, f: dict | None = None) -> str:
        f = f or RepositorioFuncionarios(con).exigir(ctx.fazenda_id, funcionario_id)
        if f.get('perfil') == 'gerente':
            raise ErroConflito('O gerente possui todas as permissões; permissões específicas valem só para funcionários')
        repo = RepositorioPermissoes(con)
        catalogo = {p['codigo']: p for p in repo.catalogo()}
        concedidas, retiradas = [], []
        for codigo, concedida in escolhas.items():
            if codigo not in catalogo:
                raise ErroValidacao(f'Permissão desconhecida: {codigo}')
            if concedida and not catalogo[codigo]['delegavel']:
                raise ErroConflito(f'A permissão {codigo} é exclusiva do gerente')
            if repo.definir(ctx.fazenda_id, funcionario_id, codigo, concedida, ctx.usuario_id):
                (concedidas if concedida else retiradas).append(catalogo[codigo]['descricao'])
        partes = []
        if concedidas:
            partes.append(f'{len(concedidas)} concedida(s)')
        if retiradas:
            partes.append(f'{len(retiradas)} retirada(s)')
        return ', '.join(partes)

    # Compatibilidade da Etapa 2: permissões pelo id do USUÁRIO.
    def permissoes_usuario(self, ctx: Contexto, usuario_id) -> dict:
        if usuario_id != ctx.usuario_id:
            ctx.exigir('equipe.gerenciar')
        f = self._funcionario_do_usuario(ctx, usuario_id)
        with self.banco.leitura() as con:
            return {'usuario_id': usuario_id, 'funcionario_id': f['id'], **self._permissoes(con, f)}

    def definir_permissoes(self, ctx: Contexto, usuario_id, dados) -> dict:
        self._escrita(ctx, 'equipe.gerenciar')
        f = self._funcionario_do_usuario(ctx, usuario_id)
        self.definir_permissoes_funcionario(ctx, f['id'], dados)
        return self.permissoes_usuario(ctx, usuario_id)

