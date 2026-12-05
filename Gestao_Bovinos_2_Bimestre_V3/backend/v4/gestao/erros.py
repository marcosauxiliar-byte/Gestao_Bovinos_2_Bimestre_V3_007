"""Exceções da aplicação e tradução de erros do SQLite (mensagens em pt-BR)."""
from __future__ import annotations

import sqlite3


class ErroAplicacao(Exception):
    status = 400

    def __init__(self, mensagem: str, status: int | None = None, detalhes=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes
        if status is not None:
            self.status = status


class ErroValidacao(ErroAplicacao):
    status = 400


class ErroAutenticacao(ErroAplicacao):
    status = 401


class ErroPermissao(ErroAplicacao):
    status = 403

    def __init__(self, mensagem: str = 'Você não tem permissão para realizar esta operação'):
        super().__init__(mensagem)


class ErroNaoEncontrado(ErroAplicacao):
    status = 404


class ErroMetodo(ErroAplicacao):
    status = 405


class ErroConflito(ErroAplicacao):
    """Regra de negócio violada (estado atual não permite a operação)."""
    status = 409


class ErroCorpoGrande(ErroAplicacao):
    status = 413


class ErroTipoConteudo(ErroAplicacao):
    status = 415


class ErroMuitasTentativas(ErroAplicacao):
    status = 429

    def __init__(self, mensagem: str, tentar_apos_segundos: int):
        super().__init__(mensagem)
        self.tentar_apos_segundos = tentar_apos_segundos


class ErroServicoExterno(ErroAplicacao):
    status = 502


class ErroIndisponivel(ErroAplicacao):
    status = 503


class ErroConfiguracao(Exception):
    """Falha na inicialização (ex.: banco em formato inesperado)."""


_PREFIXOS_SQLITE = {
    'UNIQUE constraint failed': (ErroConflito, 'Registro duplicado: já existe um cadastro com estes dados'),
    'CHECK constraint failed': (ErroValidacao, 'Dados inválidos para esta operação'),
    'FOREIGN KEY constraint failed': (ErroValidacao, 'Registro relacionado inexistente ou pertencente a outra propriedade'),
    'NOT NULL constraint failed': (ErroValidacao, 'Campo obrigatório não informado'),
    'cannot store': (ErroValidacao, 'Tipo de dado inválido'),
}


def traduzir_erro_banco(exc: sqlite3.Error) -> ErroAplicacao | None:
    """Converte erros do SQLite em erros da aplicação, sem expor detalhes internos.

    Mensagens de RAISE(ABORT, ...) dos triggers são regras de negócio escritas em
    pt-BR e podem ser exibidas. Mensagens nativas do SQLite (que citam tabelas e
    colunas) são substituídas por textos genéricos.
    """
    mensagem = str(exc)
    if isinstance(exc, sqlite3.IntegrityError):
        for prefixo, (classe, texto) in _PREFIXOS_SQLITE.items():
            if mensagem.startswith(prefixo):
                return classe(texto)
        return ErroConflito(mensagem)
    if isinstance(exc, sqlite3.OperationalError) and 'locked' in mensagem:
        return ErroIndisponivel('Banco de dados ocupado; tente novamente em instantes')
    return None
