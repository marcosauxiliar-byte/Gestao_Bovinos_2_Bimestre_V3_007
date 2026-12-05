"""Infraestrutura dos testes de integração: servidor V4 real em porta livre,
banco temporário (apagado ao final) e cliente HTTP simples."""
from __future__ import annotations

import json
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import timedelta
from pathlib import Path

sys.dont_write_bytecode = True
V4 = Path(__file__).resolve().parent.parent
if str(V4) not in sys.path:
    sys.path.insert(0, str(V4))

from gestao import tempo  # noqa: E402
from gestao.aplicacao import Aplicacao  # noqa: E402
from gestao.config import Configuracao  # noqa: E402
from gestao.email import EnviadorMemoria  # noqa: E402
from gestao.servidor_http import criar_servidor  # noqa: E402

SENHA = 'senha-forte-123'


def dia(delta: int = 0) -> str:
    return (tempo.hoje() + timedelta(days=delta)).isoformat()


class Cliente:
    def __init__(self, base: str, token: str | None = None):
        self.base, self.token = base, token

    def chamar(self, metodo, caminho, corpo=None, cabecalhos=None, bruto: bytes | None = None):
        dados = bruto if bruto is not None else (None if corpo is None else json.dumps(corpo).encode())
        h = {'Content-Type': 'application/json'}
        if self.token:
            h['Authorization'] = 'Bearer ' + self.token
        h.update(cabecalhos or {})
        req = urllib.request.Request(self.base + caminho, data=dados, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b'{}'), dict(r.headers)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read() or b'{}'), dict(e.headers)

    def get(self, caminho):
        return self.chamar('GET', caminho)[:2]

    def post(self, caminho, corpo=None):
        return self.chamar('POST', caminho, {} if corpo is None else corpo)[:2]

    def patch(self, caminho, corpo):
        return self.chamar('PATCH', caminho, corpo)[:2]

    def put(self, caminho, corpo):
        return self.chamar('PUT', caminho, corpo)[:2]

    def delete(self, caminho):
        return self.chamar('DELETE', caminho)[:2]


class BaseAPI(unittest.TestCase):
    """Cada teste recebe um banco novo e vazio e um servidor próprio."""

    config_extra: dict = {}

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='gb_v4_teste_'))
        self.config = Configuracao(caminho_banco=self.dir / 'teste_v4.sqlite3', pbkdf2_iteracoes=1000,
                                   diretorio_frontend=self.dir, **self.config_extra)
        self.email = EnviadorMemoria()
        self.app = Aplicacao(self.config, enviador=self.email)
        self.servidor = criar_servidor(self.app, '127.0.0.1', 0)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.base = f'http://127.0.0.1:{self.servidor.server_port}'
        self.anonimo = Cliente(self.base)

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        shutil.rmtree(self.dir, ignore_errors=True)

    # ------------------------------------------------------------ atalhos
    def ok(self, resposta, status=(200, 201)):
        codigo, corpo = resposta
        status = (status,) if isinstance(status, int) else status
        self.assertIn(codigo, status, corpo)
        return corpo

    def erro(self, resposta, status, trecho=''):
        codigo, corpo = resposta
        self.assertEqual(codigo, status, corpo)
        self.assertIn('error', corpo)
        self.assertIn(trecho, corpo['error'])
        return corpo['error']

    def db(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.config.caminho_banco)
        con.row_factory = sqlite3.Row
        return con

    def sql(self, consulta, *p):
        con = self.db()
        try:
            return [dict(r) for r in con.execute(consulta, p)]
        finally:
            con.close()

    def fazendeiro(self, email='gerente@fazenda.com', fazenda='Fazenda Boa Vista') -> Cliente:
        self.ok(self.anonimo.post('/api/v4/auth/cadastro', {'nome': 'Gerente', 'fazenda': fazenda, 'email': email,
                                                            'senha': SENHA}))
        return self.entrar(email)

    def entrar(self, email, senha=SENHA) -> Cliente:
        corpo = self.ok(self.anonimo.post('/api/v4/auth/login', {'email': email, 'senha': senha}))
        return Cliente(self.base, corpo['token'])

    def funcionario(self, gerente: Cliente, email='func@fazenda.com', permissoes: dict | None = None) -> Cliente:
        """Funcionário com acesso ao sistema. Etapa 3 (menor privilégio): o padrão do perfil só consulta;
        operações de escrita são concedidas individualmente em `permissoes`."""
        self.ok(gerente.post('/api/v4/convites', {'email': email}))
        codigo = self.email.mensagens[-1]['corpo'].split('Código de convite: ')[1].split()[0]
        self.ok(self.anonimo.post('/api/v4/auth/convites/aceitar', {'nome': 'Funcionário', 'email': email,
                                                                     'senha': SENHA, 'codigo': codigo}))
        cliente = self.entrar(email)
        if permissoes:
            fid = self.ok(cliente.get('/api/v4/auth/sessao'))['usuario']['funcionario_id']
            self.ok(gerente.put(f'/api/v4/funcionarios/{fid}/permissoes', {'permissoes': permissoes}))
        return cliente

    def funcionario_id(self, cliente: Cliente) -> str:
        return self.ok(cliente.get('/api/v4/auth/sessao'))['usuario']['funcionario_id']

    def usuario_id(self, cliente: Cliente) -> str:
        return self.ok(cliente.get('/api/v4/auth/sessao'))['usuario']['id']

    def pasto(self, cliente, nome='Piquete 1', capacidade=3) -> dict:
        return self.ok(cliente.post('/api/v4/pastos', {'nome': nome, 'capacidade': capacidade, 'tipo': 'Próprio'}))

    def bovino(self, cliente, ident='BR-001', sexo='Fêmea', nascimento='2024-03-10', peso=320.5) -> dict:
        return self.ok(cliente.post('/api/v4/bovinos', {'identificacao': ident, 'marca': 'BV', 'sexo': sexo,
                                                        'raca': 'Nelore', 'data_nascimento': nascimento,
                                                        'peso_kg': peso}))

    def mover(self, cliente, ids, pasto_id, motivo='Rodízio de pastagem'):
        return cliente.post('/api/v4/movimentacoes', {'bovino_ids': ids, 'pasto_destino_id': pasto_id, 'motivo': motivo})

    def vacina(self, cliente, nome='Aftosa', **extra) -> dict:
        return self.ok(cliente.post('/api/v4/tipos-vacina', {'nome': nome, 'sexo_indicado': 'Ambos', **extra}))
