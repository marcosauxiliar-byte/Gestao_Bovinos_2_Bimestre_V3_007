"""Testes das regras de integridade do schema V4 (banco em memória)."""
import sqlite3
import unittest
import uuid
from pathlib import Path

V4 = Path(__file__).resolve().parent.parent


def nid():
    return uuid.uuid4().hex


class BaseV4(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript((V4 / 'schema_tabelas.sql').read_text(encoding='utf-8'))
        self.db.executescript((V4 / 'schema_regras.sql').read_text(encoding='utf-8'))
        self.faz = self.fazenda('Fazenda A')
        self.ger = self.usuario(self.faz, 'gerente@a.com', 'gerente')
        self.fun = self.usuario(self.faz, 'func@a.com', 'funcionario')

    def tearDown(self):
        self.db.close()

    # ---- auxiliares
    def x(self, sql, *p):
        return self.db.execute(sql, p)

    def um(self, sql, *p):
        return self.db.execute(sql, p).fetchone()[0]

    def falha(self, trecho, sql, *p):
        with self.assertRaises(sqlite3.DatabaseError) as cm:
            self.db.execute(sql, p)
        self.assertIn(trecho, str(cm.exception))

    def fazenda(self, nome):
        f = nid()
        self.x('INSERT INTO fazendas (id, nome) VALUES (?,?)', f, nome)
        return f

    def usuario(self, faz, email, perfil):
        u = nid()
        self.x('INSERT INTO usuarios (id, fazenda_id, email, nome, senha_hash, perfil) VALUES (?,?,?,?,?,?)',
               u, faz, email, email.split('@')[0], 'aa:bb', perfil)
        # Etapa 3: o responsável por atividades é um FUNCIONÁRIO; cada usuário do teste ganha o seu cadastro
        # (mesmo id, como na migração da V3).
        self.x("INSERT INTO funcionarios (id, fazenda_id, nome, funcao, tipo_vinculo, email, data_inicio, "
               "acesso_sistema, usuario_id) VALUES (?,?,?,?,'Outro',?,'2026-01-01',1,?)",
               u, faz, email.split('@')[0], perfil, email, u)
        return u

    def pasto(self, nome, cap=2, faz=None):
        p = nid()
        self.x('INSERT INTO pastos (id, fazenda_id, nome, capacidade, criado_por) VALUES (?,?,?,?,?)',
               p, faz or self.faz, nome, cap, self.ger if faz is None else None)
        return p

    def bovino(self, ident, faz=None, por=None):
        b = nid()
        self.x("INSERT INTO bovinos (id, fazenda_id, identificacao, sexo, raca, data_nascimento, peso_kg, criado_por) "
               "VALUES (?,?,?,'Fêmea','Nelore','2024-01-10',320.5,?)", b, faz or self.faz, ident, por or self.fun)
        return b

    def mover(self, bov, destino, tipo=None, faz=None, lote=None):
        origem = self.um('SELECT pasto_id FROM bovinos WHERE id=?', bov)
        tipo = tipo or ('ALOCACAO' if origem is None else ('SAIDA' if destino is None else 'TRANSFERENCIA'))
        m = nid()
        self.x('INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_origem_id, pasto_destino_id, lote_id, '
               'registrado_por) VALUES (?,?,?,?,?,?,?,?)', m, faz or self.faz, bov, tipo, origem, destino, lote, self.fun)
        return m


class TestRegra1CadastroSemPasto(BaseV4):
    def test_cadastro_com_pasto_e_recusado(self):
        p = self.pasto('P1')
        self.falha('não pode ser vinculado a um pasto no cadastro inicial',
                   "INSERT INTO bovinos (id, fazenda_id, identificacao, sexo, raca, data_nascimento, peso_kg, pasto_id, "
                   "criado_por) VALUES (?,?,?,'Macho','Angus','2024-01-01',300,?,?)", nid(), self.faz, 'B1', p, self.fun)

    def test_novo_bovino_fica_ativo_vivo_e_pendente(self):
        b = self.bovino('B1')
        row = self.x('SELECT ativo, condicao, situacao_alocacao, pasto_id FROM bovinos WHERE id=?', b).fetchone()
        self.assertEqual(row, (1, 'VIVO', 'PENDENTE', None))
        self.assertEqual(self.um("SELECT count(*) FROM historico WHERE bovino_id=? AND tipo_evento='CADASTRO'", b), 1)

    def test_cadastro_inicial_nao_pode_ser_baixa_ou_inativo(self):
        self.falha('ativo e na condição VIVO',
                   "INSERT INTO bovinos (id, fazenda_id, identificacao, sexo, raca, data_nascimento, peso_kg, condicao, "
                   "data_baixa, criado_por) VALUES (?,?,?,'Macho','Angus','2024-01-01',300,'VENDIDO','2025-01-01',?)",
                   nid(), self.faz, 'B9', self.fun)

    def test_nascimento_futuro_recusado(self):
        self.falha('nascimento',
                   "INSERT INTO bovinos (id, fazenda_id, identificacao, sexo, raca, data_nascimento, peso_kg, criado_por) "
                   "VALUES (?,?,?,'Macho','Angus','2999-01-01',300,?)", nid(), self.faz, 'B2', self.fun)

    def test_edicao_nao_altera_pasto(self):
        p = self.pasto('P1')
        b = self.bovino('B1')
        self.falha('Movimentação de Pastos', 'UPDATE bovinos SET pasto_id=? WHERE id=?', p, b)

    def test_identificacao_unica_por_fazenda_mas_livre_entre_fazendas(self):
        self.bovino('B1')
        with self.assertRaises(sqlite3.IntegrityError):
            self.bovino('b1')                      # sem diferenciar maiúsculas
        outra = self.fazenda('Fazenda B')
        ub = self.usuario(outra, 'f@b.com', 'gerente')
        self.bovino('B1', faz=outra, por=ub)


class TestMovimentacoes(BaseV4):
    def test_primeira_alocacao_e_transferencia_registradas(self):
        p1, p2, b = self.pasto('P1'), self.pasto('P2'), self.bovino('B1')
        self.mover(b, p1)
        self.assertEqual(self.um('SELECT situacao_alocacao FROM bovinos WHERE id=?', b), 'ALOCADO')
        self.mover(b, p2)
        eventos = [r[0] for r in self.x("SELECT tipo_evento FROM historico WHERE bovino_id=? ORDER BY rowid", b)]
        self.assertEqual(eventos, ['CADASTRO', 'PRIMEIRA_ALOCACAO', 'MOVIMENTACAO_TRANSFERENCIA'])
        self.assertEqual(self.um('SELECT descricao FROM historico WHERE bovino_id=? AND tipo_evento=?', b,
                                 'PRIMEIRA_ALOCACAO'), 'Sem pasto → P1')

    def test_capacidade_em_lote_e_atomica(self):
        p = self.pasto('P1', cap=2)
        bs = [self.bovino(f'B{i}') for i in range(3)]
        self.x('BEGIN')
        try:
            for b in bs:
                self.mover(b, p, lote='L1')
            self.x('COMMIT')
        except sqlite3.DatabaseError as e:
            self.x('ROLLBACK')
            self.assertIn('Capacidade', str(e))
        self.assertEqual(self.um('SELECT count(*) FROM bovinos WHERE pasto_id=?', p), 0)
        self.assertEqual(self.um('SELECT count(*) FROM movimentacoes'), 0)

    def test_origem_deve_ser_posicao_atual(self):
        p1, p2, b = self.pasto('P1'), self.pasto('P2'), self.bovino('B1')
        self.falha('origem', 'INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_origem_id, pasto_destino_id, '
                   'registrado_por) VALUES (?,?,?,?,?,?,?)', nid(), self.faz, b, 'TRANSFERENCIA', p1, p2, self.fun)

    def test_pasto_inativo_nao_recebe_e_ocupado_nao_inativa(self):
        p1, p2, b = self.pasto('P1'), self.pasto('P2'), self.bovino('B1')
        self.mover(b, p1)
        self.falha('transfira-os', "UPDATE pastos SET ativo=0, inativado_em='2026-01-01', motivo_inativacao='Reforma', "
                   'atualizado_por=? WHERE id=?', self.ger, p1)
        self.x("UPDATE pastos SET ativo=0, inativado_em='2026-01-01', motivo_inativacao='Reforma', atualizado_por=? "
               'WHERE id=?', self.ger, p2)
        self.falha('inativo', 'INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_origem_id, '
                   'pasto_destino_id, registrado_por) VALUES (?,?,?,?,?,?,?)', nid(), self.faz, b, 'TRANSFERENCIA', p1, p2,
                   self.fun)

    def test_capacidade_nao_reduz_abaixo_da_ocupacao(self):
        p = self.pasto('P1', cap=2)
        self.mover(self.bovino('B1'), p)
        self.mover(self.bovino('B2'), p)
        self.falha('capacidade', 'UPDATE pastos SET capacidade=1 WHERE id=?', p)

    def test_estorno_apenas_da_ultima_e_volta_a_origem(self):
        p1, p2, b = self.pasto('P1'), self.pasto('P2'), self.bovino('B1')
        m1 = self.mover(b, p1)
        self.mover(b, p2)
        self.falha('última', 'INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_origem_id, pasto_destino_id, '
                   'movimentacao_estornada_id, motivo, registrado_por) VALUES (?,?,?,?,?,?,?,?,?)',
                   nid(), self.faz, b, 'ESTORNO', p2, None, m1, 'erro', self.ger)
        m2 = self.um('SELECT id FROM movimentacoes WHERE bovino_id=? ORDER BY rowid DESC LIMIT 1', b)
        self.x('INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_origem_id, pasto_destino_id, '
               'movimentacao_estornada_id, motivo, registrado_por) VALUES (?,?,?,?,?,?,?,?,?)',
               nid(), self.faz, b, 'ESTORNO', p2, p1, m2, 'Lançado no pasto errado', self.ger)
        self.assertEqual(self.um('SELECT pasto_id FROM bovinos WHERE id=?', b), p1)
        self.falha('imutável', 'UPDATE movimentacoes SET motivo=? WHERE id=?', 'x', m1)

    def test_isolamento_entre_fazendas(self):
        outra = self.fazenda('Fazenda B')
        pb = self.pasto('PB', faz=outra)
        b = self.bovino('B1')
        with self.assertRaises(sqlite3.DatabaseError):
            self.mover(b, pb)                       # pasto de outra fazenda
        with self.assertRaises(sqlite3.DatabaseError):
            self.mover(b, pb, faz=outra)            # bovino de outra fazenda


class TestProibicaoDeExclusao(BaseV4):
    def test_delete_bloqueado_em_todos_os_cadastros_e_eventos(self):
        p, b = self.pasto('P1'), self.bovino('B1')
        self.mover(b, p)
        alvos = {'fazendas': self.faz, 'usuarios': self.fun, 'pastos': p, 'bovinos': b}
        for tabela, ident in alvos.items():
            self.falha('proibida', f'DELETE FROM {tabela} WHERE id=?', ident)
        for tabela in ('movimentacoes', 'historico', 'auditoria'):        # já possuem linhas
            self.falha('', f'DELETE FROM {tabela}')
        # Toda tabela operacional precisa ter trigger BEFORE DELETE.
        protegidas = {r[0] for r in self.x("SELECT tbl_name FROM sqlite_master WHERE type='trigger' "
                                           "AND sql LIKE '%BEFORE DELETE%'")}
        exigidas = {'fazendas', 'usuarios', 'convites', 'pastos', 'bovinos', 'movimentacoes', 'tipos_vacina',
                    'vacinacoes', 'medicamentos', 'manejos', 'atividades', 'retificacoes', 'historico', 'auditoria'}
        self.assertEqual(exigidas - protegidas, set())
        self.assertEqual(self.um('SELECT count(*) FROM bovinos'), 1)
        self.assertEqual(self.um('SELECT count(*) FROM movimentacoes'), 1)

    def test_inativacao_exige_motivo_e_e_auditada(self):
        b = self.bovino('B1')
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("UPDATE bovinos SET ativo=0, inativado_em='2026-01-01' WHERE id=?", b)
        self.x("UPDATE bovinos SET ativo=0, inativado_em='2026-01-01', motivo_inativacao='Cadastro em duplicidade', "
               'atualizado_por=? WHERE id=?', self.ger, b)
        self.assertEqual(self.um("SELECT acao FROM auditoria WHERE entidade='bovinos' ORDER BY id DESC LIMIT 1"), 'INATIVAR')
        self.assertEqual(self.um("SELECT situacao_alocacao FROM bovinos WHERE id=?", b), 'NAO_SE_APLICA')

    def test_registros_de_fonte_migracao_nao_podem_ser_criados_pela_aplicacao(self):
        self.falha('Fonte', "INSERT INTO bovinos (id, fazenda_id, identificacao, sexo, raca, data_nascimento, peso_kg, "
                   "criado_por, fonte) VALUES (?,?,'X','Macho','Angus','2024-01-01',300,?,'MIGRACAO_V3')",
                   nid(), self.faz, self.fun)
        self.falha('Fonte', "INSERT INTO pastos (id, fazenda_id, nome, capacidade, fonte) VALUES (?,?,'PX',1,'MIGRACAO_V3')",
                   nid(), self.faz)

    def test_cancelamento_sem_motivo_e_recusado_mesmo_com_data(self):
        vac, b = nid(), self.bovino('B1')
        self.x('INSERT INTO tipos_vacina (id, fazenda_id, nome, criado_por) VALUES (?,?,?,?)', vac, self.faz, 'V', self.ger)
        v = nid()
        self.x("INSERT INTO vacinacoes (id, fazenda_id, bovino_id, tipo_vacina_id, status, data_prevista, criado_por) "
               "VALUES (?,?,?,?,'PENDENTE','2026-12-20',?)", v, self.faz, b, vac, self.fun)
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("UPDATE vacinacoes SET status='CANCELADA', cancelado_em='2026-12-01', atualizado_por=? WHERE id=?",
                   self.ger, v)

    def test_historico_e_auditoria_imutaveis(self):
        self.bovino('B1')
        self.falha('imutável', "UPDATE historico SET descricao='x'")
        self.falha('imutável', "UPDATE auditoria SET acao='CRIAR'")


class TestCondicaoDoAnimal(BaseV4):
    def baixar(self, b, cond):
        if self.um('SELECT pasto_id FROM bovinos WHERE id=?', b):
            self.mover(b, None)
        self.x("UPDATE bovinos SET condicao=?, data_baixa='2026-11-30', motivo_baixa='teste', atualizado_por=? WHERE id=?",
               cond, self.fun, b)

    def test_animal_alocado_precisa_sair_do_pasto_antes_da_baixa(self):
        p, b = self.pasto('P1'), self.bovino('B1')
        self.mover(b, p)
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("UPDATE bovinos SET condicao='MORTO', data_baixa='2026-11-30' WHERE id=?", b)
        self.baixar(b, 'MORTO')
        self.assertEqual(self.um('SELECT situacao_alocacao FROM bovinos WHERE id=?', b), 'NAO_SE_APLICA')
        self.assertEqual(self.um("SELECT count(*) FROM historico WHERE tipo_evento='BAIXA_MORTE'"), 1)

    def test_morto_nao_volta_sem_retificacao_de_gerente(self):
        b = self.bovino('B1')
        self.baixar(b, 'MORTO')
        sql_volta = ("UPDATE bovinos SET condicao='VIVO', data_baixa=NULL, motivo_baixa=NULL, atualizado_por=? "
                     "WHERE id=?")
        self.falha('retificação autorizada', sql_volta, self.ger, b)
        self.falha('gerente', 'INSERT INTO retificacoes (id, fazenda_id, entidade, registro_id, campo, valor_anterior, '
                   "valor_novo, motivo, solicitado_por, autorizado_por) VALUES (?,?,'bovinos',?,'condicao','MORTO','VIVO',"
                   "'Animal marcado como morto por engano',?,?)", nid(), self.faz, b, self.fun, self.fun)
        self.x("INSERT INTO retificacoes (id, fazenda_id, entidade, registro_id, campo, valor_anterior, valor_novo, motivo, "
               "solicitado_por, autorizado_por) VALUES (?,?,'bovinos',?,'condicao','MORTO','VIVO',"
               "'Animal marcado como morto por engano',?,?)", nid(), self.faz, b, self.fun, self.ger)
        self.x(sql_volta, self.ger, b)
        self.assertEqual(self.um('SELECT condicao FROM bovinos WHERE id=?', b), 'VIVO')
        self.assertIsNotNone(self.um('SELECT aplicada_em FROM retificacoes'))
        self.baixar(b, 'MORTO')
        self.falha('retificação autorizada', sql_volta, self.ger, b)   # autorização é de uso único

    def test_inativacao_cadastral_independe_da_condicao(self):
        b = self.bovino('B1')
        self.baixar(b, 'VENDIDO')
        self.x("UPDATE bovinos SET ativo=0, inativado_em='2026-01-01', motivo_inativacao='Lançado em duplicidade', "
               'atualizado_por=? WHERE id=?', self.ger, b)
        self.assertEqual(self.x('SELECT ativo, condicao FROM bovinos WHERE id=?', b).fetchone(), (0, 'VENDIDO'))


class TestVacinacoesManejosAtividades(BaseV4):
    def setUp(self):
        super().setUp()
        self.vac = nid()
        self.x('INSERT INTO tipos_vacina (id, fazenda_id, nome, criado_por) VALUES (?,?,?,?)', self.vac, self.faz,
               'Aftosa', self.ger)
        self.b = self.bovino('B1')

    def agendar(self):
        v = nid()
        self.x("INSERT INTO vacinacoes (id, fazenda_id, bovino_id, tipo_vacina_id, status, data_prevista, criado_por, "
               "agendado_por) VALUES (?,?,?,?,'PENDENTE','2026-12-20',?,?)", v, self.faz, self.b, self.vac, self.fun, self.fun)
        return v

    def test_um_pendente_por_animal_e_vacina(self):
        self.agendar()
        with self.assertRaises(sqlite3.IntegrityError):
            self.agendar()

    def test_ciclo_aplicar_anular_retificar(self):
        v = self.agendar()
        self.falha('futura', "UPDATE vacinacoes SET status='APLICADA', data_aplicacao='2999-01-01', atualizado_por=? "
                   'WHERE id=?', self.fun, v)
        self.x("UPDATE vacinacoes SET status='APLICADA', data_aplicacao='2026-11-30', aplicado_por=?, atualizado_por=? "
               'WHERE id=?', self.fun, self.fun, v)
        self.falha('anule', "UPDATE vacinacoes SET data_aplicacao='2026-11-29', atualizado_por=? WHERE id=?", self.fun, v)
        self.falha('Transição', "UPDATE vacinacoes SET status='PENDENTE', data_aplicacao=NULL, atualizado_por=? "
                   'WHERE id=?', self.fun, v)
        self.x("UPDATE vacinacoes SET status='ANULADA', cancelado_em='2026-12-01', cancelado_por=?, "
               "motivo_cancelamento='Aplicada em outro animal', atualizado_por=? WHERE id=?", self.ger, self.ger, v)
        self.x("INSERT INTO vacinacoes (id, fazenda_id, bovino_id, tipo_vacina_id, status, data_aplicacao, "
               "retifica_vacinacao_id, criado_por) VALUES (?,?,?,?,'APLICADA','2026-11-29',?,?)",
               nid(), self.faz, self.b, self.vac, v, self.ger)
        eventos = [r[0] for r in self.x("SELECT tipo_evento FROM historico WHERE entidade='vacinacoes' ORDER BY rowid")]
        self.assertEqual(eventos, ['VACINA_AGENDADA', 'VACINA_APLICADA', 'VACINA_ANULADA', 'VACINA_APLICADA'])

    def test_cancelamento_exige_motivo_e_tipo_inativo_bloqueia(self):
        v = self.agendar()
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("UPDATE vacinacoes SET status='CANCELADA', atualizado_por=? WHERE id=?", self.fun, v)
        self.x("UPDATE vacinacoes SET status='CANCELADA', cancelado_em='2026-12-01', motivo_cancelamento='Reagendar', "
               'cancelado_por=?, atualizado_por=? WHERE id=?', self.ger, self.ger, v)
        self.x("UPDATE tipos_vacina SET ativo=0, inativado_em='2026-12-01', motivo_inativacao='Fora de linha', "
               'atualizado_por=? WHERE id=?', self.ger, self.vac)
        self.falha('inativo', "INSERT INTO vacinacoes (id, fazenda_id, bovino_id, tipo_vacina_id, status, data_prevista, "
                   "criado_por) VALUES (?,?,?,?,'PENDENTE','2026-12-20',?)", nid(), self.faz, self.b, self.vac, self.fun)

    def test_manejo_so_pode_ser_anulado(self):
        med = nid()
        self.x('INSERT INTO medicamentos (id, fazenda_id, nome, unidade_dose, carencia_carne_dias, criado_por) '
               "VALUES (?,?,?,'mL',30,?)", med, self.faz, 'Ivermectina 1%', self.ger)
        m = nid()
        self.x("INSERT INTO manejos (id, fazenda_id, bovino_id, categoria, descricao, data_manejo, medicamento_id, dose, "
               "unidade_dose, registrado_por) VALUES (?,?,?,'Vermífugo','Dose única','2026-11-30',?,5,'mL',?)",
               m, self.faz, self.b, med, self.fun)
        self.falha('apenas anulado', "UPDATE manejos SET descricao='outra' WHERE id=?", m)
        self.x("UPDATE manejos SET status='ANULADO', anulado_em='2026-12-01', anulado_por=?, "
               "motivo_anulacao='Lançado no animal errado' WHERE id=?", self.ger, m)
        self.falha('apenas anulado', "UPDATE manejos SET status='REGISTRADO' WHERE id=?", m)

    def test_atividade_concluida_e_final(self):
        a = nid()
        self.x('INSERT INTO atividades (id, fazenda_id, descricao, responsavel_id, criado_por) VALUES (?,?,?,?,?)',
               a, self.faz, 'Revisar cerca', self.fun, self.ger)
        # Etapa 3: concluir exige informar quem EXECUTOU (funcionário) e quando; concluida_por é quem registrou.
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("UPDATE atividades SET status='CONCLUIDA', concluida_em='2026-12-01', concluida_por=?, "
                   'atualizado_por=? WHERE id=?', self.fun, self.fun, a)
        self.x("UPDATE atividades SET status='CONCLUIDA', concluida_em='2026-12-01', concluida_por=?, atualizado_por=?, "
               "executado_por=?, data_execucao='2026-12-01' WHERE id=?", self.fun, self.fun, self.fun, a)
        self.falha('imutável', "UPDATE atividades SET descricao='x' WHERE id=?", a)


class TestFuncionariosEtapa3(BaseV4):
    def diarista(self, nome='Diarista'):
        f = nid()
        self.x("INSERT INTO funcionarios (id, fazenda_id, nome, funcao, tipo_vinculo, data_inicio, criado_por) "
               "VALUES (?,?,?,'Cerca','Diarista','2026-11-01',?)", f, self.faz, nome, self.ger)
        return f

    def test_funcionario_sem_acesso_nao_exige_email_e_executa_atividade(self):
        d = self.diarista()
        self.assertIsNone(self.um('SELECT usuario_id FROM funcionarios WHERE id=?', d))
        a = nid()
        self.x('INSERT INTO atividades (id, fazenda_id, descricao, responsavel_id, criado_por) VALUES (?,?,?,?,?)',
               a, self.faz, 'Consertar cerca', d, self.ger)
        self.x("UPDATE atividades SET status='CONCLUIDA', concluida_em='2026-12-01', concluida_por=?, atualizado_por=?, "
               "executado_por=?, data_execucao='2026-12-01' WHERE id=?", self.ger, self.ger, d, a)
        linha = self.x('SELECT executado_por, concluida_por FROM atividades WHERE id=?', a).fetchone()
        self.assertEqual(linha, (d, self.ger))          # executor (funcionário) x registrador (usuário)

    def test_acesso_exige_email_e_revogacao_inativa_conta_e_sessoes(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("INSERT INTO funcionarios (id, fazenda_id, nome, funcao, tipo_vinculo, data_inicio, acesso_sistema) "
                   "VALUES (?,?,'X','Y','CLT','2026-11-01',1)", nid(), self.faz)
        self.x("INSERT INTO sessoes (token_hash, usuario_id, expira_em) VALUES (?,?,'2099-01-01T00:00:00Z')",
               'b' * 64, self.fun)
        self.x('UPDATE funcionarios SET acesso_sistema=0, atualizado_por=? WHERE id=?', self.ger, self.fun)
        self.assertEqual(self.um('SELECT ativo FROM usuarios WHERE id=?', self.fun), 0)
        self.assertEqual(self.um('SELECT motivo_revogacao FROM sessoes'), 'USUARIO_INATIVADO')
        self.falha('Conceda o acesso', "UPDATE usuarios SET ativo=1, inativado_em=NULL, motivo_inativacao=NULL "
                   'WHERE id=?', self.fun)

    def test_permissao_exclusiva_e_gerente_recusados_e_cpf_valido(self):
        self.falha('exclusiva do gerente', "INSERT INTO funcionario_permissoes (fazenda_id, funcionario_id, permissao, "
                   "concedida, atualizado_por) VALUES (?,?,'equipe.gerenciar',1,?)", self.faz, self.fun, self.ger)
        self.falha('gerente possui todas', "INSERT INTO funcionario_permissoes (fazenda_id, funcionario_id, permissao, "
                   "concedida, atualizado_por) VALUES (?,?,'bovinos.venda',1,?)", self.faz, self.ger, self.ger)
        with self.assertRaises(sqlite3.IntegrityError):
            self.x("INSERT INTO funcionarios (id, fazenda_id, nome, funcao, tipo_vinculo, data_inicio, cpf) "
                   "VALUES (?,?,'X','Y','CLT','2026-11-01','123.456.789-0')", nid(), self.faz)
        self.falha('proibida', 'DELETE FROM funcionarios WHERE id=?', self.fun)

    def test_atividade_para_funcionario_inativo_recusada(self):
        d = self.diarista()
        self.x("UPDATE funcionarios SET ativo=0, inativado_em='2026-12-01', motivo_inativacao='Fim do contrato' "
               'WHERE id=?', d)
        self.falha('Responsável inexistente ou inativo',
                   'INSERT INTO atividades (id, fazenda_id, descricao, responsavel_id, criado_por) VALUES (?,?,?,?,?)',
                   nid(), self.faz, 'Roçar pasto', d, self.ger)

    def test_notificacao_aberta_unica_por_chave(self):
        sql = ("INSERT INTO notificacoes (id, fazenda_id, chave, tipo, natureza, prioridade, titulo, mensagem, link, "
               "permissao) VALUES (?,?,'PASTO_LOTADO:x','PASTO_LOTADO','PENDENCIA','ALTA','t','m','/pastos',"
               "'pastos.consultar')")
        n1 = nid()
        self.x(sql, n1, self.faz)
        with self.assertRaises(sqlite3.IntegrityError):
            self.x(sql, nid(), self.faz)                      # duplicidade em aberto
        self.x("UPDATE notificacoes SET resolvida_em='2026-12-02T10:00:00Z' WHERE id=?", n1)
        self.x(sql, nid(), self.faz)                          # situação voltou: nova notificação
        self.falha('imutável', "UPDATE notificacoes SET resolvida_em=NULL WHERE id=?", n1)
        self.falha('proibida', 'DELETE FROM notificacoes WHERE id=?', n1)


class TestUsuarios(BaseV4):
    def test_ultimo_gerente_nao_pode_ser_inativado(self):
        self.falha('gerente ativo', "UPDATE usuarios SET ativo=0, inativado_em='2026-12-01', motivo_inativacao='Saiu' "
                   'WHERE id=?', self.ger)

    def test_inativar_funcionario_revoga_sessoes(self):
        self.x("INSERT INTO sessoes (token_hash, usuario_id, expira_em) VALUES (?,?,'2099-01-01T00:00:00Z')",
               'a' * 64, self.fun)
        self.x("UPDATE usuarios SET ativo=0, inativado_em='2026-12-01', motivo_inativacao='Desligado', atualizado_por=? "
               'WHERE id=?', self.ger, self.fun)
        self.assertEqual(self.um('SELECT motivo_revogacao FROM sessoes'), 'USUARIO_INATIVADO')
        self.assertNotIn('senha', self.um("SELECT dados_novos FROM auditoria WHERE entidade='usuarios' "
                                          "ORDER BY id DESC LIMIT 1").replace('senha_alterada', ''))


if __name__ == '__main__':
    unittest.main()
