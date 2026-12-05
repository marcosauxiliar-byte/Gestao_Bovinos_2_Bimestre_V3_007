"""Regressão: a API da V3 (usada pelo frontend atual) continua funcionando no backend V4.

TestContratoV3xV4 executa o MESMO roteiro (com as mesmas requisições que o
frontend envia) no server.py original da V3 (backend/legado_v3/server.py) e no adaptador da V4, e compara o
formato e o conteúdo de /api/state.
"""
import gc
import importlib.util
import os
import warnings
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from apoio import SENHA, BaseAPI, Cliente, dia

SERVER_V3 = Path(__file__).resolve().parents[2] / 'legado_v3' / 'server.py'


def roteiro_frontend(c: Cliente, base: str, testes: unittest.TestCase) -> dict:
    """Sequência de chamadas idêntica às feitas pelo frontend (Sistema.tsx)."""
    anon = Cliente(base)

    def ok(resp):
        testes.assertEqual(resp[0], 200, resp[1])
        return resp[1]
    ok(anon.post('/api/register', {'nome': 'Gerente', 'fazenda': 'Fazenda Teste', 'email': 'g@teste.com',
                                   'senha': SENHA}))
    c.token = ok(anon.post('/api/login', {'email': 'g@teste.com', 'senha': SENHA}))['token']
    for nome, cap in (('Piquete 1', '3'), ('Piquete 2', '2')):
        ok(c.post('/api/save', {'kind': 'pastos', 'data': {'nome': nome, 'capacidade': cap, 'tipo': 'Próprio'}}))
    ok(c.post('/api/save', {'kind': 'vacinas', 'data': {'nome': 'Aftosa', 'sexo': 'Ambos', 'idade': '3 a 8 meses'}}))
    for i in range(1, 5):
        ok(c.post('/api/save', {'kind': 'bovinos', 'data': {
            'id': f'BR-{i:03}', 'marca': 'BV', 'sexo': 'Fêmea' if i % 2 else 'Macho', 'raca': 'Nelore',
            'nascimento': '2024-03-01', 'peso': str(250 + i * 10)}}))
    estado = ok(c.get('/api/state'))
    pastos = {p['nome']: p['id'] for p in estado['pastos']}
    ok(c.post('/api/batch', {'kind': 'movimento', 'ids': ['BR-001', 'BR-002'], 'data': {'pasto': pastos['Piquete 1']}}))
    ok(c.post('/api/batch', {'kind': 'movimento', 'ids': ['BR-002'], 'data': {'pasto': pastos['Piquete 2']}}))
    ok(c.post('/api/batch', {'kind': 'agendar', 'ids': ['BR-001', 'BR-003'],
                             'data': {'vacina': 'Aftosa', 'dataPrevista': dia(10)}}))
    ok(c.post('/api/batch', {'kind': 'vacinar', 'ids': ['BR-001'], 'data': {'vacina': 'Aftosa', 'dataAplicacao': dia()}}))
    ok(c.post('/api/save', {'kind': 'manejo', 'data': {'animal': 'BR-002', 'categoria': 'Vermífugo',
                                                       'descricao': 'Ivermectina 1% 5 mL', 'dataAplicacao': dia()}}))
    ficha = next(b for b in ok(c.get('/api/state'))['bovinos'] if b['id'] == 'BR-004')
    ok(c.post('/api/save', {'kind': 'bovinos', 'data': {**ficha, 'editar': 1, 'marca': 'BV2', 'sexo': 'Macho',
                                                        'raca': 'Angus', 'peso': '333', 'nascimento': '2024-03-01',
                                                        'situacao': 'Vendido'}}))
    ok(c.post('/api/save', {'kind': 'tarefas', 'data': {'descricao': 'Conferir bebedouros', 'responsavel': 'g@teste.com',
                                                        'prazo': dia(3)}}))
    tarefa = ok(c.get('/api/state'))['tarefas'][0]
    ok(c.post('/api/save', {'kind': 'tarefas', 'data': {'id': tarefa['id'], 'concluir': True}}))
    return ok(c.get('/api/state'))


class TestContratoV3xV4(BaseAPI):
    def executar_v3(self, copiar_banco_para: Path | None = None) -> dict:
        pasta = tempfile.mkdtemp(prefix='gb_v3_teste_')
        anterior = os.environ.get('DB_PATH')
        os.environ['DB_PATH'] = os.path.join(pasta, 'v3.sqlite3')
        try:
            spec = importlib.util.spec_from_file_location('server_v3_regressao', SERVER_V3)
            v3 = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(v3)
            httpd = v3.ThreadingHTTPServer(('127.0.0.1', 0), v3.Handler)
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            base = f'http://127.0.0.1:{httpd.server_port}'
            try:
                estado = roteiro_frontend(Cliente(base), base, self)
            finally:
                httpd.shutdown()
                httpd.server_close()
            if copiar_banco_para is not None:
                shutil.copyfile(os.environ['DB_PATH'], copiar_banco_para)
            with warnings.catch_warnings():
                # O server.py da V3 não fecha suas conexões (achado da auditoria); descartamos aqui.
                warnings.simplefilter('ignore', ResourceWarning)
                del v3, httpd
                gc.collect()
            return estado
        finally:
            if anterior is None:
                os.environ.pop('DB_PATH', None)
            else:
                os.environ['DB_PATH'] = anterior
            shutil.rmtree(pasta, ignore_errors=True)

    def test_mesmo_roteiro_mesmo_estado(self):
        v3 = self.executar_v3()
        v4 = roteiro_frontend(Cliente(self.base), self.base, self)
        self.assertEqual(set(v3), set(v4))                     # mesmas coleções em /api/state
        for colecao in ('bovinos', 'pastos', 'vacinas', 'vacinacoes', 'manejo', 'tarefas', 'equipe', 'config'):
            with self.subTest(colecao=colecao):
                self.assertEqual(len(v3[colecao]), len(v4[colecao]))
                # mesmos campos que o frontend lê ("editar" era lixo gravado pela V3 junto com o registro)
                campos_v3 = set().union(*(set(x) for x in v3[colecao])) - {'editar'}
                campos_v4 = set().union(*(set(x) for x in v4[colecao]))
                self.assertEqual(campos_v3, campos_v4)
                for item in v4[colecao]:
                    self.assertEqual(set(item), campos_v4)
        self.assertEqual(v3['user'], v4['user'])
        normal = lambda lista: sorted((b['id'], b['marca'], b['sexo'], b['raca'], float(b['peso']), b['nascimento'],
                                       b['pasto'], b['situacao']) for b in lista)
        self.assertEqual(normal(v3['bovinos']), normal(v4['bovinos']))
        chave_vac = lambda lista: sorted((x['animal'], x['vacina'], x['status'], x['dataPrevista'],
                                          x.get('dataAplicacao', '')) for x in lista)
        self.assertEqual(chave_vac(v3['vacinacoes']), chave_vac(v4['vacinacoes']))
        self.assertEqual([t['status'] for t in v3['tarefas']], [t['status'] for t in v4['tarefas']])
        self.assertTrue(v4['historico'])                       # histórico continua exposto ao frontend


class TestMigracaoParaBackendV4(TestContratoV3xV4):
    def test_banco_v3_migrado_abre_no_backend_v4(self):
        origem = self.dir / 'v3_copia.sqlite3'
        estado_v3 = self.executar_v3(copiar_banco_para=origem)
        from migrar_v3_para_v4 import Migrador
        destino = self.dir / 'migrado' / 'v4.sqlite3'
        relatorio = Migrador(origem, destino).executar()
        self.assertIn(relatorio['resultado'], ('SUCESSO', 'SUCESSO_COM_ALERTAS'))
        from gestao.aplicacao import Aplicacao
        from gestao.config import Configuracao
        from gestao.servidor_http import criar_servidor
        app = Aplicacao(Configuracao(caminho_banco=destino, pbkdf2_iteracoes=1000, diretorio_frontend=self.dir),
                        enviador=None)
        srv = criar_servidor(app, '127.0.0.1', 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            base = f'http://127.0.0.1:{srv.server_port}'
            # A senha cadastrada na V3 (formato legado salt:hash) continua válida.
            token = self.ok(Cliente(base).post('/api/login', {'email': 'g@teste.com', 'senha': SENHA}))['token']
            c = Cliente(base, token)
            estado_v4 = self.ok(c.get('/api/state'))
            normal = lambda lista: sorted((b['id'], b['pasto'], b['situacao']) for b in lista)
            self.assertEqual(normal(estado_v3['bovinos']), normal(estado_v4['bovinos']))
            # Após a migração, as regras da V4 valem: cadastro novo sem pasto e exclusão proibida.
            self.ok(c.post('/api/save', {'kind': 'bovinos', 'data': {'id': 'BR-NOVO', 'marca': 'BV', 'sexo': 'Macho',
                                                                     'raca': 'Nelore', 'nascimento': '2024-05-01',
                                                                     'peso': '280.5'}}))
            novo = self.ok(c.get('/api/v4/bovinos?q=BR-NOVO'))['itens'][0]
            self.assertEqual(novo['situacao_alocacao'], 'PENDENTE')
            self.erro(c.delete(f'/api/v4/bovinos/{novo["id"]}'), 405)
        finally:
            srv.shutdown()
            srv.server_close()

    test_mesmo_roteiro_mesmo_estado = None


class TestAdaptadorV3(BaseAPI):
    def setUp(self):
        super().setUp()
        self.g = Cliente(self.base)
        roteiro_frontend(self.g, self.base, self)
        self.estado = self.ok(self.g.get('/api/state'))

    def ficha(self, ident):
        return next(b for b in self.ok(self.g.get('/api/state'))['bovinos'] if b['id'] == ident)

    def test_campos_arbitrarios_e_pasto_no_cadastro_sao_recusados(self):
        novo = {'id': 'BR-100', 'marca': 'BV', 'sexo': 'Macho', 'raca': 'Nelore', 'nascimento': '2024-01-01', 'peso': '300'}
        self.erro(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**novo, 'admin': True}}), 400, 'não permitido')
        self.erro(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**novo, 'pasto': 'Piquete 1'}}), 400,
                  'não pode ser vinculado a um pasto')
        self.erro(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**novo, 'situacao': 'Morto'}}), 400)
        self.erro(self.g.post('/api/save', {'kind': 'pastos', 'data': {'id': self.estado['pastos'][0]['id'],
                                                                       'nome': 'Renomeado', 'capacidade': 9}}), 400)
        self.erro(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**novo, 'peso': '-3'}}), 400, 'Peso')
        self.ok(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**novo, 'peso': '301.5'}}))
        self.assertEqual(self.ficha('BR-100')['peso'], 301.5)

    def test_ficha_nao_altera_pasto_e_venda_nao_volta_sem_retificacao(self):
        ficha = self.ficha('BR-001')
        self.ok(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**ficha, 'editar': 1, 'peso': '299.9'}}))
        self.erro(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**ficha, 'editar': 1, 'pasto': 'Piquete 2'}}),
                  409, 'Movimentação de Pastos')
        vendido = self.ficha('BR-004')
        self.assertEqual((vendido['situacao'], vendido['pasto']), ('Vendido', ''))
        self.erro(self.g.post('/api/save', {'kind': 'bovinos', 'data': {**vendido, 'editar': 1, 'situacao': 'Ativo'}}),
                  409, 'retificação autorizada')

    def test_vacina_duplicada_e_movimento_lotado(self):
        self.erro(self.g.post('/api/save', {'kind': 'vacinas', 'data': {'nome': 'aftosa', 'sexo': '', 'idade': ''}}),
                  409, 'Já existe')
        p2 = next(p['id'] for p in self.estado['pastos'] if p['nome'] == 'Piquete 2')
        self.ok(self.g.post('/api/save', {'kind': 'movimento', 'data': {'animal': 'BR-003', 'pasto': p2}}))
        self.erro(self.g.post('/api/batch', {'kind': 'movimento', 'ids': ['BR-001'], 'data': {'pasto': p2}}), 409,
                  'Capacidade insuficiente')

    def test_convite_funcionario_tarefas_e_permissoes(self):
        self.ok(self.g.post('/api/invite', {'email': 'f@teste.com'}))
        codigo = self.email.mensagens[-1]['corpo'].split('Código de convite: ')[1].split()[0]
        self.ok(self.anonimo.post('/api/join', {'nome': 'Func', 'email': 'f@teste.com', 'senha': SENHA, 'codigo': codigo}))
        f = Cliente(self.base, self.ok(self.anonimo.post('/api/login', {'email': 'f@teste.com', 'senha': SENHA}))['token'])
        self.ok(self.g.post('/api/save', {'kind': 'tarefas', 'data': {'descricao': 'Vacinar bezerros',
                                                                      'responsavel': 'f@teste.com', 'prazo': dia(2)}}))
        estado_f = self.ok(f.get('/api/state'))
        self.assertEqual(estado_f['user']['role'], 'funcionario')
        self.assertEqual([t['descricao'] for t in estado_f['tarefas']], ['Vacinar bezerros'])   # só as próprias
        self.ok(f.post('/api/save', {'kind': 'tarefas', 'data': {'id': estado_f['tarefas'][0]['id'], 'concluir': True}}))
        self.erro(f.post('/api/save', {'kind': 'pastos', 'data': {'nome': 'X', 'capacidade': '1', 'tipo': 'Próprio'}}),
                  403)
        # Etapa 3: nenhuma consulta é automática — sem bovinos.consultar o estado vem sem o rebanho.
        self.assertEqual(estado_f['bovinos'], [])
        fid = self.ok(f.get('/api/v4/auth/sessao'))['usuario']['id']
        self.ok(self.g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'bovinos.consultar': True}}))
        ficha = next(b for b in self.ok(f.get('/api/state'))['bovinos'] if b['id'] == 'BR-003')
        self.erro(f.post('/api/save', {'kind': 'bovinos', 'data': {**ficha, 'editar': 1, 'situacao': 'Morto'}}), 403)
        manejo = {'kind': 'manejo', 'data': {'animal': 'BR-003', 'categoria': 'Outro', 'descricao': 'Curativo',
                                             'dataAplicacao': dia()}}
        self.erro(f.post('/api/save', manejo), 403)          # Etapa 3: menor privilégio (escrita só com concessão)
        self.ok(self.g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'manejos.registrar': True}}))
        self.ok(f.post('/api/save', manejo))
        # Com a permissão específica de morte concedida, a ficha antiga registra a morte.
        self.ok(self.g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'bovinos.morte': True,
                                                                                'bovinos.editar': False}}))
        self.ok(f.post('/api/save', {'kind': 'bovinos', 'data': {**ficha, 'editar': 1, 'situacao': 'Morto'}}))
        self.assertEqual(self.ficha('BR-003')['situacao'], 'Morto')
        self.ok(f.post('/api/logout', {}))
        self.erro(f.get('/api/state'), 401, 'Sessão inválida')

    def test_estado_reflete_inativacoes(self):
        p1 = next(p['id'] for p in self.estado['pastos'] if p['nome'] == 'Piquete 1')
        bov = self.ok(self.g.get('/api/v4/bovinos?q=BR-001'))['itens'][0]
        self.ok(self.g.post(f'/api/v4/bovinos/{bov["id"]}/inativar', {'motivo': 'Cadastro duplicado'}))
        self.ok(self.g.post(f'/api/v4/pastos/{p1}/inativar', {'motivo': 'Reforma'}))
        estado = self.ok(self.g.get('/api/state'))
        self.assertEqual(self.ficha('BR-001')['situacao'], 'Inativo')
        self.assertNotIn(p1, [p['id'] for p in estado['pastos']])
        self.assertIn('Primeira alocação', [h['evento'] for h in estado['historico']])


if __name__ == '__main__':
    unittest.main()
