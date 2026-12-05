"""Testes da migração V3 -> V4 com um banco V3 sintético cheio de inconsistências."""
import hashlib
import importlib.util
import json
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

V4 = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location('migrar_v3_para_v4', V4 / 'migrar_v3_para_v4.py')
mig = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mig)

# Mesmo schema criado por backend/legado_v3/server.py (V3).
SCHEMA_V3 = ('CREATE TABLE users(email TEXT PRIMARY KEY,nome TEXT,farm TEXT,role TEXT,pw TEXT);'
             'CREATE TABLE sessions(token TEXT PRIMARY KEY,email TEXT,expires INTEGER);'
             'CREATE TABLE invites(code TEXT PRIMARY KEY,email TEXT,farm TEXT,expires INTEGER);'
             'CREATE TABLE records(farm TEXT,kind TEXT,id TEXT,data TEXT,PRIMARY KEY(farm,kind,id));')
F1, F2 = 'a' * 24, 'b' * 24


def senha_v3(p, s='00' * 16):
    """Mesmo algoritmo de backend/legado_v3/server.py (PBKDF2, 600 mil iterações)."""
    return s + ':' + hashlib.pbkdf2_hmac('sha256', p.encode(), bytes.fromhex(s), 600000).hex()


def criar_v3(caminho: Path):
    c = sqlite3.connect(caminho)
    c.executescript(SCHEMA_V3)
    pw = senha_v3('senha1234')
    c.executemany('INSERT INTO users VALUES (?,?,?,?,?)', [
        ('gerente@a.com', 'Gerente A', F1, 'gerente', pw),
        ('func@a.com', 'Func A', F1, 'funcionario', pw),
        ('gerente@b.com', 'Gerente B', F2, 'gerente', pw)])
    c.execute('INSERT INTO sessions VALUES (?,?,?)', ('c' * 64, 'gerente@a.com', 4102444800))
    c.execute('INSERT INTO invites VALUES (?,?,?,?)', ('d' * 64, 'novo@a.com', F1, 4102444800))

    def rec(farm, kind, id_, data):
        c.execute('INSERT INTO records VALUES (?,?,?,?)',
                  (farm, kind, id_, data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)))

    rec(F1, 'config', 'farm', {'id': 'farm', 'nome': 'Fazenda Boa Vista'})
    rec(F2, 'config', 'farm', {'id': 'farm', 'nome': 'Sítio B'})
    rec(F1, 'pastos', 'p1', {'id': 'p1', 'nome': 'Pasto A', 'capacidade': 2, 'tipo': 'Próprio'})
    rec(F1, 'pastos', 'p2', {'id': 'p2', 'nome': 'pasto a ', 'capacidade': 5, 'tipo': 'Alugado'})   # duplicado
    rec(F1, 'pastos', 'p3', {'id': 'p3', 'nome': 'Brejo', 'capacidade': 'abc'})                    # capacidade inválida
    rec(F2, 'pastos', 'p1', {'id': 'p1', 'nome': 'Pasto A', 'capacidade': 3})                      # mesmo id, outra fazenda
    rec(F1, 'vacinas', 'v1', {'id': 'v1', 'nome': 'Aftosa', 'sexo': 'Ambos', 'idade': '6 meses'})
    rec(F1, 'vacinas', 'v2', {'id': 'v2', 'nome': 'aftosa', 'sexo': 'qualquer um'})                # duplicada
    bov = lambda **k: {'marca': 'M', 'sexo': 'Fêmea', 'raca': 'Nelore', 'peso': '300', 'nascimento': '2024-01-01',
                       'pasto': '', 'situacao': 'Ativo', **k}
    rec(F1, 'bovinos', 'B1', bov(id='B1', pasto='Pasto A'))
    rec(F1, 'bovinos', 'B2', bov(id='B2', pasto='pasto a'))                                # nome aproximado
    rec(F1, 'bovinos', 'B3', bov(id='B3', pasto='Pasto A'))                                # excede capacidade 2
    rec(F1, 'bovinos', 'B4', bov(id='B4', pasto='Pasto Fantasma'))                         # pasto inexistente
    rec(F1, 'bovinos', 'B5', bov(id='B5', pasto='Brejo', situacao='Vendido'))              # vendido com pasto
    rec(F1, 'bovinos', 'B6', bov(id='B6', situacao='Falecido'))
    rec(F1, 'bovinos', 'B7', bov(id='B7', situacao='Qualquer', sexo='X', peso='-5', admin=True, editar=1))
    rec(F1, 'bovinos', 'b1', bov(id='b1'))                                                 # identificação duplicada
    rec(F2, 'bovinos', 'B1', bov(id='B1', pasto='Pasto A'))                                # mesmo brinco, outra fazenda
    rec(F1, 'vacinacoes', 'x1', {'id': 'x1', 'animal': 'B1', 'vacina': 'Aftosa', 'dataPrevista': '2026-12-20', 'status': 'Pendente'})
    rec(F1, 'vacinacoes', 'x2', {'id': 'x2', 'animal': 'B1', 'vacina': 'aftosa', 'dataPrevista': '2026-12-21', 'status': 'Pendente'})
    rec(F1, 'vacinacoes', 'x3', {'id': 'x3', 'animal': 'B2', 'vacina': 'Aftosa', 'dataPrevista': '2026-10-01',
                                 'dataAplicacao': '2026-10-02', 'status': 'Em dia'})
    rec(F1, 'vacinacoes', 'x4', {'id': 'x4', 'animal': 'ZZ9', 'vacina': 'Brucelose', 'dataPrevista': '2026-12-01', 'status': 'Pendente'})
    rec(F1, 'manejo', 'm1', {'id': 'm1', 'animal': 'B1', 'categoria': 'Vermífugo', 'descricao': 'Ivermectina',
                             'dataAplicacao': '2026-11-01', 'responsavel': 'func@a.com'})
    rec(F1, 'manejo', 'm2', {'id': 'm2', 'animal': 'B1', 'categoria': 'Banho', 'descricao': 'x',
                             'dataAplicacao': 'ontem', 'responsavel': 'func@a.com'})                       # sem data válida
    rec(F1, 'tarefas', 't1', {'id': 't1', 'descricao': 'Cerca', 'responsavel': 'func@a.com', 'prazo': '2026-12-10', 'status': 'Concluída'})
    rec(F1, 'tarefas', 't2', {'id': 't2', 'descricao': 'Cocho', 'responsavel': 'saiu@a.com', 'status': 'Pendente'})
    rec(F1, 'historico', 'h1', {'id': 'h1', 'animal': 'B1', 'evento': 'movimento', 'descricao': 'Sem pasto → Pasto A',
                                'data': '2026-11-01 10:00', 'responsavel': 'func@a.com'})
    rec(F1, 'historico', 'h2', {'id': 'h2', 'animal': 'QQ', 'evento': 'bovinos', 'descricao': '', 'data': '?', 'responsavel': 'x'})
    rec(F1, 'estoque', 'e1', {'id': 'e1', 'item': 'sal'})                                   # kind desconhecido
    rec(F1, 'bovinos', 'B8', '{json quebrado')
    c.commit()
    c.close()


class TestMigracao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix='migracao_v4_'))
        cls.origem = cls.dir / 'dados.sqlite3'
        criar_v3(cls.origem)
        cls.sha_antes = mig.sha256_arquivo(cls.origem)
        cls.destino = cls.dir / 'saida' / 'dados_v4.sqlite3'
        cls.rel = mig.Migrador(cls.origem, cls.destino).executar()
        cls.db = sqlite3.connect(cls.destino)
        cls.db.execute('PRAGMA foreign_keys = ON')
        cls.codigos = {i['codigo'] for i in cls.rel['inconsistencias']}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        shutil.rmtree(cls.dir, ignore_errors=True)

    def um(self, sql, *p):
        return self.db.execute(sql, p).fetchone()[0]

    def bov(self, ident, farm=F1):
        return self.db.execute('SELECT * FROM bovinos WHERE identificacao=? AND fazenda_id=?', (ident, farm)).fetchone()

    def test_origem_intacta_e_relatorios_gerados(self):
        self.assertEqual(mig.sha256_arquivo(self.origem), self.sha_antes)
        self.assertTrue(Path(str(self.destino) + '.relatorio_migracao.json').is_file())
        self.assertTrue(Path(str(self.destino) + '.relatorio_migracao.md').is_file())
        self.assertFalse(self.destino.with_name(self.destino.name + '.em_andamento').exists())

    def test_nenhuma_linha_descartada(self):
        v = self.rel['validacao']
        self.assertTrue(v['todas_as_linhas_preservadas'])
        self.assertEqual(v['foreign_key_check'], 0)
        self.assertEqual(v['integrity_check'], 'ok')
        self.assertEqual(self.um("SELECT count(*) FROM legado_registros_v3 WHERE dados_json LIKE '%pbkdf%'"), 0)

    def test_inconsistencias_identificadas(self):
        esperados = {'PASTO_DUPLICADO', 'PASTO_CAPACIDADE_INVALIDA', 'VACINA_DUPLICADA', 'VACINA_SEXO_TEXTO_LIVRE',
                     'BOVINO_PASTO_INEXISTENTE', 'BOVINO_INATIVO_COM_PASTO', 'BOVINO_SITUACAO_DESCONHECIDA',
                     'BOVINO_SITUACAO_LEGADA', 'BOVINO_SEXO_INVALIDO', 'BOVINO_PESO_INVALIDO', 'BOVINO_CAMPOS_EXTRAS',
                     'BOVINO_IDENTIFICACAO_DUPLICADA', 'BOVINO_PASTO_NOME_APROXIMADO', 'PASTO_ACIMA_DA_CAPACIDADE',
                     'VACINACAO_PENDENTE_DUPLICADA', 'BOVINO_INEXISTENTE', 'VACINA_INEXISTENTE', 'MANEJO_SEM_DATA',
                     'ATIVIDADE_SEM_RESPONSAVEL', 'HISTORICO_DATA_INVALIDA', 'KIND_DESCONHECIDO', 'JSON_INVALIDO'}
        self.assertEqual(esperados - self.codigos, set())

    def test_relacionamentos_por_id(self):
        b1, b2 = self.bov('B1'), self.bov('B2')
        p_a = self.um("SELECT id FROM pastos WHERE fazenda_id=? AND nome='Pasto A'", F1)
        self.assertEqual(b1[8], p_a)                      # pasto_id
        self.assertEqual(b2[8], p_a)                      # 'pasto a' resolvido para o pasto ativo canônico
        self.assertEqual(self.um("SELECT ativo FROM pastos WHERE id='p2'"), 0)
        self.assertEqual(self.um('SELECT count(DISTINCT tipo_vacina_id) FROM vacinacoes WHERE fazenda_id=? AND '
                                 "tipo_vacina_id IN (SELECT id FROM tipos_vacina WHERE nome='Aftosa' COLLATE NOCASE)", F1), 1)

    def test_bovino_em_pasto_inexistente_fica_pendente(self):
        self.assertEqual(self.um("SELECT situacao_alocacao FROM bovinos WHERE identificacao='B4'"), 'PENDENTE')

    def test_estados_separados(self):
        self.assertEqual(self.um("SELECT condicao || ativo || situacao_alocacao FROM bovinos WHERE identificacao='B5'"),
                         'VENDIDO1NAO_SE_APLICA')
        self.assertEqual(self.um("SELECT condicao FROM bovinos WHERE identificacao='B6'"), 'MORTO')
        self.assertEqual(self.um("SELECT ativo FROM bovinos WHERE identificacao='B7'"), 0)
        self.assertEqual(self.um("SELECT count(*) FROM bovinos WHERE identificacao LIKE 'b1 #dup%'"), 1)
        # última posição do vendido preservada em movimentação de migração
        self.assertEqual(self.um("SELECT count(*) FROM movimentacoes m JOIN bovinos b ON b.id=m.bovino_id "
                                 "WHERE b.identificacao='B5' AND m.pasto_origem_id='p3'"), 1)

    def test_isolamento_mesmo_id_em_fazendas_diferentes(self):
        self.assertIsNotNone(self.bov('B1', F2))
        p_f2 = self.bov('B1', F2)[8]
        self.assertEqual(self.um('SELECT fazenda_id FROM pastos WHERE id=?', p_f2), F2)
        self.assertEqual(self.rel['validacao']['vinculos_entre_fazendas'], 0)

    def test_regras_ativas_apos_migracao(self):
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("DELETE FROM bovinos WHERE identificacao='B1'")
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("UPDATE bovinos SET pasto_id=NULL WHERE identificacao='B1'")

    def test_senha_v3_continua_valida(self):
        h = self.um("SELECT senha_hash FROM usuarios WHERE email='gerente@a.com'")
        self.assertEqual(senha_v3('senha1234', h.split(':')[0]), h)

    def test_destino_existente_nao_e_sobrescrito(self):
        with self.assertRaises(mig.ErroMigracao):
            mig.Migrador(self.origem, self.destino).executar()

    def test_falha_nao_deixa_destino(self):
        ruim = self.dir / 'nao_v3.sqlite3'
        sqlite3.connect(ruim).execute('CREATE TABLE x(a)').connection.close()
        destino = self.dir / 'falha' / 'v4.sqlite3'
        with self.assertRaises(mig.ErroMigracao):
            mig.Migrador(ruim, destino).executar()
        self.assertFalse(destino.exists())


class TestPermissoesMigradas(unittest.TestCase):
    """Etapa 3: nenhuma consulta é automática para funcionários. Quem já usava a V3 mantém as consultas que
    tinha, mas como concessões EXPLÍCITAS (funcionario_permissoes), visíveis e revogáveis pelo gerente."""

    @classmethod
    def setUpClass(cls):
        import sys
        sys.path.insert(0, str(V4))
        from gestao.aplicacao import Aplicacao
        from gestao.config import Configuracao
        from gestao.rotas import Requisicao
        cls.Requisicao = Requisicao
        cls.dir = Path(tempfile.mkdtemp(prefix='migracao_perm_'))
        origem = cls.dir / 'dados.sqlite3'
        criar_v3(origem)
        cls.destino = cls.dir / 'saida' / 'dados_v4.sqlite3'
        mig.Migrador(origem, cls.destino).executar()
        cls.db = sqlite3.connect(cls.destino)
        cls.app = Aplicacao(Configuracao.do_ambiente({'GB_DB_PATH': str(cls.destino)}), enviador=None)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        shutil.rmtree(cls.dir, ignore_errors=True)

    def concessoes(self, email):
        return self.db.execute(
            'SELECT fp.permissao, fp.concedida FROM funcionario_permissoes fp '
            'JOIN funcionarios f ON f.id = fp.funcionario_id AND f.fazenda_id = fp.fazenda_id '
            'JOIN usuarios u ON u.id = f.usuario_id WHERE u.email = ?', (email,)).fetchall()

    def chamar(self, metodo, caminho, corpo=None, token=None):
        r = self.app.processar(self.Requisicao(metodo=metodo, caminho=caminho, corpo=corpo, token=token))
        return r.status, r.corpo

    def entrar(self, email):
        status, corpo = self.chamar('POST', '/api/v4/auth/login', {'email': email, 'senha': 'senha1234'})
        self.assertEqual(status, 200, corpo)
        return corpo['token']

    def permissoes_da_sessao(self, token):
        status, corpo = self.chamar('GET', '/api/v4/auth/sessao', token=token)
        self.assertEqual(status, 200, corpo)
        return set(corpo['permissoes'])

    def test_funcionario_migrado_recebe_as_consultas_da_v3_como_concessoes_explicitas(self):
        linhas = self.concessoes('func@a.com')
        self.assertEqual({p for p, _ in linhas}, set(mig.CONSULTAS_V3))
        self.assertTrue(all(c == 1 for _, c in linhas))
        # somente consultas: nenhuma operação de escrita é concedida pela migração
        self.assertTrue(all(p.endswith('.consultar') for p, _ in linhas))
        # gerentes não recebem concessões específicas (já têm todas pelo perfil)
        self.assertEqual(self.concessoes('gerente@a.com'), [])
        self.assertEqual(self.concessoes('gerente@b.com'), [])
        # o padrão do perfil continua mínimo: a migração não altera perfil_permissoes
        padrao = {r[0] for r in self.db.execute("SELECT permissao FROM perfil_permissoes WHERE perfil='funcionario'")}
        self.assertEqual(padrao, {'atividades.concluir', 'notificacoes.consultar'})

    def test_permissoes_migradas_sao_efetivas_e_revogaveis_pelo_gerente(self):
        token_func = self.entrar('func@a.com')
        efetivas = self.permissoes_da_sessao(token_func)
        self.assertEqual(efetivas, set(mig.CONSULTAS_V3) | {'atividades.concluir', 'notificacoes.consultar'})
        self.assertEqual(self.chamar('GET', '/api/v4/bovinos', token=token_func)[0], 200)
        self.assertEqual(self.chamar('POST', '/api/v4/pastos', {'nome': 'X', 'capacidade': 1}, token_func)[0], 403)

        token_ger = self.entrar('gerente@a.com')
        status, catalogo = self.chamar('GET', '/api/v4/funcionarios', token=token_ger)
        self.assertEqual(status, 200, catalogo)
        fid = next(f['id'] for f in catalogo['itens'] if f.get('email') == 'func@a.com')
        status, corpo = self.chamar('PUT', f'/api/v4/funcionarios/{fid}/permissoes',
                                    {'permissoes': {'bovinos.consultar': False}}, token_ger)
        self.assertEqual(status, 200, corpo)

        # efeito imediato na sessão já aberta do funcionário
        self.assertNotIn('bovinos.consultar', self.permissoes_da_sessao(token_func))
        self.assertEqual(self.chamar('GET', '/api/v4/bovinos', token=token_func)[0], 403)
        self.assertIn(('bovinos.consultar', 0), self.concessoes('func@a.com'))


if __name__ == '__main__':
    unittest.main()
