"""Atividades (as "tarefas" da V3): distribuição, lançamento, conclusão e cancelamento.

Etapa 3: o responsável e o executor são FUNCIONÁRIOS (podem não ter acesso ao
sistema, como um diarista). Quem registra a informação é sempre o USUÁRIO
autenticado (concluida_por / criado_por). Assim o sistema distingue quem
executou a atividade de quem a lançou.
"""
from __future__ import annotations

from .. import tempo
from ..erros import ErroConflito, ErroNaoEncontrado, ErroPermissao
from ..modelos import Contexto
from ..repositorios import RepositorioAtividades, RepositorioBovinos, RepositorioFuncionarios, RepositorioPastos
from ..validacao import MOTIVO, Data, Escolha, Esquema, Texto
from .base import Servico
from .notificacoes import notificar_atividade

_VINCULOS = {
    'bovino_id': Texto('Bovino', maximo=64),
    'pasto_id': Texto('Pasto', maximo=64),
}
ESQ_ATIVIDADE = Esquema({
    'descricao': Texto('Descrição', obrigatorio=True, maximo=300),
    'responsavel_id': Texto('Responsável', obrigatorio=True, maximo=64),
    'prazo': Data('Prazo', nao_passada=True),
    **_VINCULOS,
})
ESQ_REALIZADA = Esquema({
    'descricao': Texto('Descrição', obrigatorio=True, maximo=300),
    'executado_por': Texto('Executado por', obrigatorio=True, maximo=64),
    'data_execucao': Data('Data de execução', obrigatorio=True, nao_futura=True),
    'observacao_execucao': Texto('Observação', maximo=500, multilinha=True),
    **_VINCULOS,
})
ESQ_CONCLUIR = Esquema({
    'executado_por': Texto('Executado por', maximo=64),
    'data_execucao': Data('Data de execução', nao_futura=True),
    'observacao_execucao': Texto('Observação', maximo=500, multilinha=True),
})
FILTROS = {'status': Escolha('Status', ('PENDENTE', 'CONCLUIDA', 'CANCELADA'))}


class ServicoAtividades(Servico):
    def listar(self, ctx: Contexto, filtros: dict | None = None) -> list[dict]:
        ctx.exigir_algum('atividades.consultar', 'atividades.concluir', 'atividades.cadastrar')
        filtros = filtros or {}
        with self.banco.leitura() as con:
            repo = RepositorioAtividades(con)
            if ctx.pode('atividades.consultar'):
                return repo.listar(ctx.fazenda_id, status=filtros.get('status'))
            if not ctx.funcionario_id:
                return []
            # Sem a permissão de consulta geral: apenas as atividades do próprio funcionário.
            return repo.listar(ctx.fazenda_id, responsavel_id=ctx.funcionario_id, status=filtros.get('status'))

    # ---------------------------------------------------------------- validações comuns
    @staticmethod
    def _funcionario_ativo(con, ctx, funcionario_id, rotulo) -> dict:
        f = RepositorioFuncionarios(con).obter(ctx.fazenda_id, funcionario_id)
        if f is None or not f['ativo']:
            raise ErroConflito(f'{rotulo} inexistente ou inativo')
        return f

    @staticmethod
    def _vinculos(con, ctx, d) -> None:
        if d.get('bovino_id'):
            b = RepositorioBovinos(con).obter(ctx.fazenda_id, d['bovino_id'])
            if b is None:
                raise ErroNaoEncontrado('Bovino não encontrado')
            if not b['ativo'] or b['condicao'] != 'VIVO':
                raise ErroConflito(f'Bovino {b["identificacao"]}: atividades só para animais ativos e vivos')
        if d.get('pasto_id'):
            p = RepositorioPastos(con).obter(ctx.fazenda_id, d['pasto_id'])
            if p is None:
                raise ErroNaoEncontrado('Pasto não encontrado')
            if not p['ativo']:
                raise ErroConflito(f'O pasto {p["nome"]} está inativo')

    # ---------------------------------------------------------------- operações
    def criar(self, ctx: Contexto, dados) -> dict:
        """Distribui uma atividade a um funcionário (com ou sem acesso ao sistema)."""
        self._escrita(ctx, 'atividades.cadastrar')
        d = ESQ_ATIVIDADE.validar(dados)
        with self.banco.transacao() as con:
            resp = self._funcionario_ativo(con, ctx, d['responsavel_id'], 'Responsável')
            self._vinculos(con, ctx, d)
            repo = RepositorioAtividades(con)
            aid = repo.inserir(ctx.fazenda_id, {**d, 'responsavel_email': resp['email'], 'criado_por': ctx.usuario_id,
                                                'atualizado_por': ctx.usuario_id})
            atividade = repo.obter(ctx.fazenda_id, aid)
            notificar_atividade(con, ctx, atividade)
            return atividade

    def registrar_realizada(self, ctx: Contexto, dados) -> dict:
        """Lança uma atividade JÁ EXECUTADA (ex.: por um diarista sem acesso ao sistema)."""
        self._escrita(ctx, 'atividades.cadastrar')
        d = ESQ_REALIZADA.validar(dados)
        with self.banco.transacao() as con:
            executor = self._funcionario_ativo(con, ctx, d['executado_por'], 'Funcionário executor')
            self._vinculos(con, ctx, d)
            repo = RepositorioAtividades(con)
            aid = repo.inserir(ctx.fazenda_id, {
                **d, 'responsavel_id': d['executado_por'], 'responsavel_email': executor['email'],
                'status': 'CONCLUIDA', 'concluida_em': tempo.agora_utc(), 'concluida_por': ctx.usuario_id,
                'criado_por': ctx.usuario_id, 'atualizado_por': ctx.usuario_id})
            return repo.obter(ctx.fazenda_id, aid)

    def _pendente(self, con, ctx, atividade_id) -> dict:
        a = RepositorioAtividades(con).obter(ctx.fazenda_id, atividade_id)
        if a is None:
            raise ErroNaoEncontrado('Atividade não encontrada')
        if a['status'] != 'PENDENTE':
            raise ErroConflito('A atividade já foi concluída ou cancelada')
        return a

    def concluir(self, ctx: Contexto, atividade_id, dados) -> dict:
        """O responsável conclui a própria atividade; quem distribui atividades pode registrar
        a conclusão em nome de qualquer funcionário (ex.: diarista sem acesso)."""
        ctx.exigir_fazenda_ativa()
        d = ESQ_CONCLUIR.validar(dados)
        with self.banco.transacao() as con:
            a = self._pendente(con, ctx, atividade_id)
            proprio = a['responsavel_id'] == ctx.funcionario_id and ctx.pode('atividades.concluir')
            if not (proprio or ctx.pode('atividades.cadastrar')):
                raise ErroPermissao('Somente o responsável ou quem distribui atividades pode concluí-la')
            executor = d.get('executado_por') or a['responsavel_id']
            if executor != a['responsavel_id'] and not ctx.pode('atividades.cadastrar'):
                raise ErroPermissao('Somente quem distribui atividades pode indicar outro executor')
            self._funcionario_ativo(con, ctx, executor, 'Funcionário executor')
            data = d.get('data_execucao') or tempo.hoje().isoformat()
            repo = RepositorioAtividades(con)
            repo.atualizar(atividade_id, ctx.usuario_id, {
                'status': 'CONCLUIDA', 'executado_por': executor, 'data_execucao': data,
                'observacao_execucao': d.get('observacao_execucao'),
                'concluida_em': tempo.agora_utc(), 'concluida_por': ctx.usuario_id})
            return repo.obter(ctx.fazenda_id, atividade_id)

    def cancelar(self, ctx: Contexto, atividade_id, dados) -> dict:
        self._escrita(ctx, 'atividades.cancelar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            self._pendente(con, ctx, atividade_id)
            repo = RepositorioAtividades(con)
            repo.atualizar(atividade_id, ctx.usuario_id, {'status': 'CANCELADA', 'cancelada_em': tempo.agora_utc(),
                                                          'cancelada_por': ctx.usuario_id,
                                                          'motivo_cancelamento': d['motivo']})
            return repo.obter(ctx.fazenda_id, atividade_id)
