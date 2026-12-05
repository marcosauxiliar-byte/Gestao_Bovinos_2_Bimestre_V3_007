"""Cadastro de bovinos, baixa (venda/morte), inativação e retificação.

Regra obrigatória: todo bovino novo nasce ATIVO, VIVO, PENDENTE de alocação e
com pasto NULL. O pasto nunca é informado no cadastro nem na edição; só muda
pela Movimentação de Pastos (ver servicos/pastos.py).
"""
from __future__ import annotations

from .. import tempo
from ..erros import ErroConflito, ErroValidacao
from ..modelos import (CONDICOES, CONDICOES_BAIXA, MSG_PASTO_NA_EDICAO, MSG_PASTO_NO_CADASTRO, SEXOS, Contexto,
                       booleanos)
from ..repositorios import RepositorioBovinos, RepositorioRetificacoes, RepositorioVacinacoes
from ..validacao import MOTIVO, Data, Decimal, Escolha, Esquema, Texto
from .base import Servico
from .notificacoes import notificar_baixa
from .pastos import registrar_saida_do_pasto

_CAMPOS_CADASTRAIS = {
    'marca': Texto('Marca', obrigatorio=True, maximo=60),
    'sexo': Escolha('Sexo', SEXOS, obrigatorio=True),
    'raca': Texto('Raça', obrigatorio=True, maximo=60),
    'data_nascimento': Data('Data de nascimento', obrigatorio=True, nao_futura=True),
    'peso_kg': Decimal('Peso (kg)', obrigatorio=True, maximo=3000, casas=2),
}
_PROIBIDOS_PASTO = {c: MSG_PASTO_NO_CADASTRO for c in ('pasto_id', 'pasto', 'pasto_nome', 'situacao_alocacao')}

ESQ_CRIAR = Esquema(
    {'identificacao': Texto('Identificação', obrigatorio=True, maximo=40), **_CAMPOS_CADASTRAIS},
    {**_PROIBIDOS_PASTO,
     'condicao': 'Todo bovino novo é cadastrado na condição Vivo; use a operação de baixa para venda ou morte',
     'ativo': 'Todo bovino novo é cadastrado ativo',
     'id': 'Campo não permitido nesta operação: id', 'fazenda_id': 'Campo não permitido nesta operação: fazenda_id'})

ESQ_EDITAR = Esquema(
    _CAMPOS_CADASTRAIS,
    {**{c: MSG_PASTO_NA_EDICAO for c in _PROIBIDOS_PASTO},
     'identificacao': 'A identificação só pode ser corrigida por retificação autorizada pelo gerente',
     'condicao': 'Para venda ou morte use a operação de baixa; para desfazê-las, a retificação autorizada',
     'ativo': 'Use as operações de inativar e reativar',
     'id': 'Campo não permitido nesta operação: id', 'fazenda_id': 'Campo não permitido nesta operação: fazenda_id'})

ESQ_BAIXA = Esquema({
    'condicao': Escolha('Condição', CONDICOES_BAIXA, obrigatorio=True),
    'data_baixa': Data('Data da baixa', obrigatorio=True, nao_futura=True),
    'motivo': Texto('Motivo', obrigatorio=True, minimo=3, maximo=300),
}, _PROIBIDOS_PASTO)

ESQ_RETIFICACAO = Esquema({
    'campo': Escolha('Campo', ('condicao', 'identificacao'), obrigatorio=True),
    'valor_novo': Texto('Valor novo', obrigatorio=True, maximo=40),
    'motivo': Texto('Motivo', obrigatorio=True, minimo=10, maximo=500),
})


def _resposta(b: dict | None) -> dict | None:
    return booleanos(b, 'ativo')


def cancelar_agendamentos_pendentes(con, ctx: Contexto, bovino_id: str, motivo: str) -> None:
    repo = RepositorioVacinacoes(con)
    for vid in repo.pendentes_do_bovino(bovino_id):
        repo.atualizar(vid, ctx.usuario_id, {'status': 'CANCELADA', 'cancelado_em': tempo.agora_utc(),
                                             'cancelado_por': ctx.usuario_id, 'motivo_cancelamento': motivo})


class ServicoBovinos(Servico):
    # ---------------------------------------------------------------- consultas
    def listar(self, ctx: Contexto, filtros: dict) -> list[dict]:
        ctx.exigir('bovinos.consultar')
        with self.banco.leitura() as con:
            return [_resposta(b) for b in RepositorioBovinos(con).listar(ctx.fazenda_id, filtros)]

    def pesquisar(self, ctx: Contexto, filtros: dict, pagina: int = 1, por_pagina: int = 50) -> dict:
        """Pesquisa paginada (evita carregar o rebanho inteiro nas telas)."""
        ctx.exigir('bovinos.consultar')
        with self.banco.leitura() as con:
            repo = RepositorioBovinos(con)
            total = repo.contar(ctx.fazenda_id, filtros)
            itens = repo.listar(ctx.fazenda_id, filtros, limite=por_pagina, deslocamento=(pagina - 1) * por_pagina)
        return {'itens': [_resposta(b) for b in itens], 'total': total, 'pagina': pagina, 'por_pagina': por_pagina}

    def obter(self, ctx: Contexto, bovino_id) -> dict:
        ctx.exigir('bovinos.consultar')
        with self.banco.leitura() as con:
            b = _resposta(RepositorioBovinos(con).exigir(ctx.fazenda_id, bovino_id))
            b['retificacoes'] = RepositorioRetificacoes(con).listar(ctx.fazenda_id, bovino_id)
            return b

    # ---------------------------------------------------------------- cadastro
    def criar(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'bovinos.cadastrar')
        d = ESQ_CRIAR.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioBovinos(con)
            if repo.identificacao_em_uso(ctx.fazenda_id, d['identificacao']):
                raise ErroConflito('Identificação já cadastrada nesta propriedade')
            # pasto_id, condicao e ativo NÃO são informados: o banco aplica pasto NULL,
            # VIVO e ativo (e o trigger tr_bovinos_cadastro_inicial recusa qualquer outro valor).
            bovino_id = repo.inserir(ctx.fazenda_id, ctx.usuario_id, d)
            return _resposta(repo.obter(ctx.fazenda_id, bovino_id))

    def editar(self, ctx: Contexto, bovino_id, dados) -> dict:
        self._escrita(ctx, 'bovinos.editar')
        d = ESQ_EDITAR.validar(dados, parcial=True)
        with self.banco.transacao() as con:
            repo = RepositorioBovinos(con)
            atual = repo.exigir(ctx.fazenda_id, bovino_id)
            if not atual['ativo']:
                raise ErroConflito('Cadastro inativo: reative o bovino antes de editar')
            nascimento = d.get('data_nascimento', atual['data_nascimento'])
            if atual['data_baixa'] and nascimento and nascimento > atual['data_baixa']:
                raise ErroValidacao('A data de nascimento não pode ser posterior à data da baixa')
            mudancas = {k: v for k, v in d.items() if v != atual[k]}
            if mudancas:
                repo.atualizar(ctx.fazenda_id, bovino_id, ctx.usuario_id, mudancas)
            return _resposta(repo.obter(ctx.fazenda_id, bovino_id))

    # ---------------------------------------------------------------- baixa (venda/morte)
    def registrar_baixa(self, ctx: Contexto, bovino_id, dados) -> dict:
        d = ESQ_BAIXA.validar(dados)
        # Venda e morte exigem permissões específicas (separadas) concedidas pelo gerente.
        self._escrita(ctx, 'bovinos.venda' if d['condicao'] == 'VENDIDO' else 'bovinos.morte')
        with self.banco.transacao() as con:
            repo = RepositorioBovinos(con)
            b = repo.exigir(ctx.fazenda_id, bovino_id)
            if not b['ativo']:
                raise ErroConflito('Cadastro inativo: reative o bovino antes de registrar a baixa')
            if b['condicao'] != 'VIVO':
                raise ErroConflito('O bovino já possui baixa registrada; para corrigi-la use a retificação autorizada')
            if b['data_nascimento'] and d['data_baixa'] < b['data_nascimento']:
                raise ErroValidacao('A data da baixa não pode ser anterior ao nascimento')
            evento = 'venda' if d['condicao'] == 'VENDIDO' else 'morte'
            registrar_saida_do_pasto(con, ctx, b, f'Saída por {evento}: {d["motivo"]}')
            cancelar_agendamentos_pendentes(con, ctx, bovino_id, f'Cancelado automaticamente: registro de {evento}')
            repo.atualizar(ctx.fazenda_id, bovino_id, ctx.usuario_id,
                           {'condicao': d['condicao'], 'data_baixa': d['data_baixa'], 'motivo_baixa': d['motivo']})
            notificar_baixa(con, ctx, b, d['condicao'], d['data_baixa'], d['motivo'])
            return _resposta(repo.obter(ctx.fazenda_id, bovino_id))

    # ---------------------------------------------------------------- ativação
    def inativar(self, ctx: Contexto, bovino_id, dados) -> dict:
        self._escrita(ctx, 'bovinos.inativar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioBovinos(con)
            b = repo.exigir(ctx.fazenda_id, bovino_id)
            if not b['ativo']:
                raise ErroConflito('O bovino já está inativo')
            registrar_saida_do_pasto(con, ctx, b, f'Saída por inativação do cadastro: {d["motivo"]}')
            cancelar_agendamentos_pendentes(con, ctx, bovino_id, 'Cancelado automaticamente: cadastro inativado')
            repo.inativar(ctx.fazenda_id, bovino_id, ctx.usuario_id, d['motivo'])
            return _resposta(repo.obter(ctx.fazenda_id, bovino_id))

    def reativar(self, ctx: Contexto, bovino_id, dados) -> dict:
        self._escrita(ctx, 'bovinos.reativar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioBovinos(con)
            b = repo.exigir(ctx.fazenda_id, bovino_id)
            if b['ativo']:
                raise ErroConflito('O bovino já está ativo')
            # Reativar o cadastro não altera a condição: um animal vendido ou morto continua assim.
            repo.reativar(ctx.fazenda_id, bovino_id, ctx.usuario_id)
            return _resposta(repo.obter(ctx.fazenda_id, bovino_id))

    # ---------------------------------------------------------------- retificação
    def retificar(self, ctx: Contexto, bovino_id, dados) -> dict:
        """Correção extraordinária autorizada pelo gerente (uso único, auditada)."""
        self._escrita(ctx, 'bovinos.retificar')
        d = ESQ_RETIFICACAO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioBovinos(con)
            b = repo.exigir(ctx.fazenda_id, bovino_id)
            campo = d['campo']
            if campo == 'condicao':
                novo = d['valor_novo'].upper()
                if novo not in CONDICOES:
                    raise ErroValidacao('Condição inválida; use VIVO, VENDIDO ou MORTO')
                if b['condicao'] == 'VIVO':
                    raise ErroConflito('O bovino está vivo; para registrar venda ou morte use a operação de baixa')
                if novo == b['condicao']:
                    raise ErroConflito('O valor novo é igual ao atual')
                anterior = b['condicao']
                mudancas = {'condicao': novo}
                if novo == 'VIVO':
                    mudancas.update(data_baixa=None, motivo_baixa=None)   # volta pendente de alocação
            else:
                novo = d['valor_novo']
                if novo.casefold() == b['identificacao'].casefold():
                    # identificação é única sem distinção de maiúsculas (COLLATE NOCASE)
                    raise ErroConflito('O valor novo é igual ao atual (sem distinção de maiúsculas e minúsculas)')
                if repo.identificacao_em_uso(ctx.fazenda_id, novo, ignorar_id=bovino_id):
                    raise ErroConflito('Identificação já cadastrada nesta propriedade')
                anterior = b['identificacao']
                mudancas = {'identificacao': novo}
            RepositorioRetificacoes(con).inserir(ctx.fazenda_id, {
                'registro_id': bovino_id, 'campo': campo, 'valor_anterior': anterior, 'valor_novo': novo,
                'motivo': d['motivo'], 'solicitado_por': ctx.usuario_id, 'autorizado_por': ctx.usuario_id})
            repo.atualizar(ctx.fazenda_id, bovino_id, ctx.usuario_id, mudancas)
        return self.obter(ctx, bovino_id)
