"""Conexão com o SQLite, criação do schema e controle de transações.

* Uma conexão por operação, sempre fechada ao final (inclusive em erro).
* Escritas usam BEGIN IMMEDIATE (bloqueio de escrita curto, apenas durante o SQL;
  hash de senha e envio de e-mail acontecem FORA da transação).
* Transações são reentrantes por thread: um serviço pode chamar outro dentro da
  mesma transação, e tudo é confirmado ou desfeito junto (atomicidade).
"""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from .erros import ErroConfiguracao

DIRETORIO_SCHEMA = Path(__file__).resolve().parent.parent
SCHEMA_TABELAS = DIRETORIO_SCHEMA / 'schema_tabelas.sql'
SCHEMA_REGRAS = DIRETORIO_SCHEMA / 'schema_regras.sql'
VERSAO_SCHEMA = 5


class BancoDados:
    def __init__(self, caminho: Path | str):
        self.caminho = Path(caminho)
        self._local = threading.local()

    # ------------------------------------------------------------ conexões
    def conectar(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.caminho, timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA foreign_keys = ON')
        con.execute('PRAGMA busy_timeout = 10000')
        return con

    @contextmanager
    def transacao(self):
        """Transação de escrita (reentrante na mesma thread)."""
        atual = getattr(self._local, 'con', None)
        if atual is not None:
            yield atual
            return
        con = self.conectar()
        self._local.con = con
        try:
            con.execute('BEGIN IMMEDIATE')
            yield con
            con.execute('COMMIT')
        except BaseException:
            if con.in_transaction:
                con.execute('ROLLBACK')
            raise
        finally:
            self._local.con = None
            con.close()

    @contextmanager
    def leitura(self):
        """Leitura com visão consistente (ou reaproveita a transação aberta)."""
        atual = getattr(self._local, 'con', None)
        if atual is not None:
            yield atual
            return
        con = self.conectar()
        try:
            con.execute('BEGIN')
            yield con
        finally:
            if con.in_transaction:
                con.execute('ROLLBACK')
            con.close()

    # ------------------------------------------------------------ schema
    def inicializar(self) -> str:
        """Cria o schema num banco vazio ou valida um banco V4 existente.

        Nunca insere dados fictícios: o banco novo contém apenas os dados de
        referência (perfis e permissões). Recusa bancos no formato da V3.
        """
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        con = self.conectar()
        try:
            tabelas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if 'records' in tabelas and 'fazendas' not in tabelas:
                raise ErroConfiguracao(
                    'O arquivo informado é um banco da V3. Ele não será alterado. '
                    'Execute a migração autorizada (migrar_v3_para_v4.py) e aponte GB_DB_PATH para o banco gerado.')
            if not tabelas:
                script = SCHEMA_TABELAS.read_text(encoding='utf-8') + '\n' + SCHEMA_REGRAS.read_text(encoding='utf-8')
                try:
                    con.executescript('BEGIN;\n' + script + '\nCOMMIT;')
                except sqlite3.Error:
                    if con.in_transaction:
                        con.execute('ROLLBACK')
                    raise
                con.execute('PRAGMA journal_mode = WAL')
                return 'criado'
            if 'schema_versao' not in tabelas or 'funcionarios' not in tabelas:
                raise ErroConfiguracao('Banco em formato desconhecido ou de versão anterior; nada foi alterado.')
            versao = con.execute('SELECT max(versao) FROM schema_versao').fetchone()[0]
            if versao != VERSAO_SCHEMA:
                raise ErroConfiguracao(f'Versão de schema não suportada: {versao}')
            gatilhos = con.execute("SELECT count(*) FROM sqlite_master WHERE type='trigger'").fetchone()[0]
            if gatilhos == 0:
                raise ErroConfiguracao('As regras de integridade (triggers) não estão instaladas neste banco.')
            con.execute('PRAGMA journal_mode = WAL')
            return 'existente'
        finally:
            con.close()
