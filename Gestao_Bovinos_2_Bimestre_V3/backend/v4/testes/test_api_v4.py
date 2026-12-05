"""Testes de integração da API V4 (servidor HTTP real + banco SQLite temporário)."""
import sqlite3
import threading
import unittest
import urllib.request

from apoio import SENHA, BaseAPI, Cliente, dia


class TestCadastroBovino(BaseAPI):
    def test_cadastro_sem_pasto_fica_ativo_vivo_e_pendente(self):
        g = self.fazendeiro()
        b = self.bovino(g)
        self.assertEqual((b['ativo'], b['condicao'], b['situacao_alocacao'], b['pasto_id']),
                         (True, 'VIVO', 'PENDENTE', None))
        self.assertEqual(b['peso_kg'], 320.5)
        hist = self.ok(g.get(f'/api/v4/bovinos/{b["id"]}/historico'))['itens']
        self.assertEqual([h['tipo_evento'] for h in hist], ['CADASTRO'])

    def test_cadastro_informando_pasto_e_recusado(self):
        g = self.fazendeiro()
        p = self.pasto(g)
        corpo = {'identificacao': 'BR-9', 'marca': 'BV', 'sexo': 'Macho', 'raca': 'Angus',
                 'data_nascimento': '2024-01-01', 'peso_kg': 300}
        for campo in ('pasto_id', 'pasto'):
            self.erro(g.post('/api/v4/bovinos', {**corpo, campo: p['id']}), 400, 'não pode ser vinculado a um pasto')
        self.assertEqual(self.sql('SELECT count(*) AS n FROM bovinos')[0]['n'], 0)

    def test_validacoes_do_cadastro(self):
        g = self.fazendeiro()
        base = {'identificacao': 'X1', 'marca': 'BV', 'sexo': 'Fêmea', 'raca': 'Nelore',
                'data_nascimento': '2024-01-01', 'peso_kg': 300}
        casos = [({'data_nascimento': dia(1)}, 'posterior à data atual'),
                 ({'data_nascimento': '2024-02-30'}, 'data inexistente'),
                 ({'peso_kg': 0}, 'maior que zero'), ({'peso_kg': -5}, 'Peso'), ({'peso_kg': 'abc'}, 'Peso'),
                 ({'peso_kg': 300.123}, 'casas decimais'), ({'sexo': 'Outro'}, 'Sexo'),
                 ({'identificacao': '  '}, 'Identificação'), ({'raca': None}, 'Raça')]
        for alteracao, trecho in casos:
            with self.subTest(alteracao=alteracao):
                self.erro(g.post('/api/v4/bovinos', {**base, **alteracao}), 400, trecho)
        self.assertEqual(self.ok(g.post('/api/v4/bovinos', {**base, 'peso_kg': '412,75'}))['peso_kg'], 412.75)
        self.erro(g.post('/api/v4/bovinos', {**base, 'identificacao': 'x1'}), 409, 'já cadastrada')

    def test_edicao_nao_altera_pasto_nem_identificacao(self):
        g = self.fazendeiro()
        p, b = self.pasto(g), self.bovino(g)
        self.erro(g.patch(f'/api/v4/bovinos/{b["id"]}', {'pasto_id': p['id']}), 400, 'Movimentação de Pastos')
        self.erro(g.patch(f'/api/v4/bovinos/{b["id"]}', {'identificacao': 'NOVA'}), 400, 'retificação')
        self.erro(g.patch(f'/api/v4/bovinos/{b["id"]}', {'condicao': 'MORTO'}), 400, 'baixa')
        editado = self.ok(g.patch(f'/api/v4/bovinos/{b["id"]}', {'peso_kg': 333.25, 'raca': 'Angus'}))
        self.assertEqual((editado['peso_kg'], editado['raca'], editado['pasto_id']), (333.25, 'Angus', None))


class TestMovimentacao(BaseAPI):
    def setUp(self):
        super().setUp()
        self.g = self.fazendeiro()
        self.p1, self.p2 = self.pasto(self.g, 'Piquete 1', 2), self.pasto(self.g, 'Piquete 2', 3)
        self.bs = [self.bovino(self.g, f'BR-{i}')['id'] for i in range(1, 5)]

    def test_primeira_alocacao_registra_origem_destino_data_motivo_responsavel(self):
        r = self.ok(self.mover(self.g, [self.bs[0]], self.p1['id'], 'Entrada no rebanho'))
        m = r['movimentacoes'][0]
        self.assertEqual((m['tipo'], m['pasto_origem_id'], m['pasto_destino_id'], m['motivo'], m['data_movimentacao'],
                          m['responsavel_email']), ('ALOCACAO', None, self.p1['id'], 'Entrada no rebanho', dia(),
                                                    'gerente@fazenda.com'))
        self.assertIsNone(r['lote_id'])
        b = self.ok(self.g.get(f'/api/v4/bovinos/{self.bs[0]}'))
        self.assertEqual((b['situacao_alocacao'], b['pasto_nome']), ('ALOCADO', 'Piquete 1'))
        eventos = [h['tipo_evento'] for h in self.ok(self.g.get(f'/api/v4/bovinos/{self.bs[0]}/historico'))['itens']]
        self.assertEqual(eventos[0], 'PRIMEIRA_ALOCACAO')

    def test_transferencia_individual_e_coletiva(self):
        self.ok(self.mover(self.g, self.bs[:2], self.p1['id']))
        individual = self.ok(self.mover(self.g, [self.bs[0]], self.p2['id']))['movimentacoes'][0]
        self.assertEqual((individual['tipo'], individual['pasto_origem_id']), ('TRANSFERENCIA', self.p1['id']))
        lote = self.ok(self.mover(self.g, [self.bs[1], self.bs[2]], self.p2['id']))
        self.assertIsNotNone(lote['lote_id'])
        self.assertEqual(sorted(m['tipo'] for m in lote['movimentacoes']), ['ALOCACAO', 'TRANSFERENCIA'])
        self.assertEqual(self.ok(self.g.get(f'/api/v4/pastos/{self.p2["id"]}'))['ocupacao'], 3)
        filtrado = self.ok(self.g.get(f'/api/v4/movimentacoes?lote_id={lote["lote_id"]}'))
        self.assertEqual(filtrado['total'], 2)

    def test_capacidade_maxima(self):
        self.ok(self.mover(self.g, self.bs[:2], self.p1['id']))
        self.erro(self.mover(self.g, [self.bs[2]], self.p1['id']), 409, 'Capacidade insuficiente')
        self.erro(self.mover(self.g, [self.bs[0]], self.p1['id']), 409, 'já está no pasto')

    def test_rollback_da_movimentacao_coletiva(self):
        # Capacidade: 3 animais para 2 vagas -> nenhum é movido.
        self.erro(self.mover(self.g, self.bs[:3], self.p1['id']), 409, 'Nenhum animal foi movimentado')
        # Um animal inválido (vendido) no meio do lote -> nada é gravado.
        self.ok(self.g.post(f'/api/v4/bovinos/{self.bs[3]}/baixa',
                            {'condicao': 'VENDIDO', 'data_baixa': dia(), 'motivo': 'Venda para frigorífico'}))
        self.erro(self.mover(self.g, [self.bs[0], self.bs[3]], self.p2['id']), 409, 'ativos e vivos')
        self.assertEqual(self.sql("SELECT count(*) AS n FROM movimentacoes")[0]['n'], 0)
        self.assertEqual(self.sql("SELECT count(*) AS n FROM bovinos WHERE pasto_id IS NOT NULL")[0]['n'], 0)

    def test_estorno_da_ultima_movimentacao(self):
        m1 = self.ok(self.mover(self.g, [self.bs[0]], self.p1['id']))['movimentacoes'][0]
        m2 = self.ok(self.mover(self.g, [self.bs[0]], self.p2['id']))['movimentacoes'][0]
        self.erro(self.g.post(f'/api/v4/movimentacoes/{m1["id"]}/estornar', {'motivo': 'Erro'}), 409, 'última')
        est = self.ok(self.g.post(f'/api/v4/movimentacoes/{m2["id"]}/estornar', {'motivo': 'Lançado errado'}))
        self.assertEqual((est['tipo'], est['pasto_destino_id']), ('ESTORNO', self.p1['id']))
        self.erro(self.g.post(f'/api/v4/movimentacoes/{m2["id"]}/estornar', {'motivo': 'De novo'}), 409, 'estornad')

    def test_movimentacao_exige_motivo_e_data_valida(self):
        corpo = {'bovino_ids': [self.bs[0]], 'pasto_destino_id': self.p1['id']}
        self.erro(self.g.post('/api/v4/movimentacoes', corpo), 400, 'Motivo')
        self.erro(self.g.post('/api/v4/movimentacoes', {**corpo, 'motivo': 'ok ok', 'data_movimentacao': dia(1)}),
                  400, 'posterior')
        self.erro(self.g.post('/api/v4/movimentacoes', {**corpo, 'motivo': 'Rodízio', 'pasto_destino_id': 'naoexiste'}),
                  404, 'Pasto de destino')


class TestAtivacaoInativacao(BaseAPI):
    def test_bovino_inativar_libera_pasto_e_reativar_volta_pendente(self):
        g = self.fazendeiro()
        p, b = self.pasto(g), self.bovino(g)
        self.ok(self.mover(g, [b['id']], p['id']))
        self.erro(g.post(f'/api/v4/bovinos/{b["id"]}/inativar', {}), 400, 'Motivo')
        inativo = self.ok(g.post(f'/api/v4/bovinos/{b["id"]}/inativar', {'motivo': 'Lançado em duplicidade'}))
        self.assertEqual((inativo['ativo'], inativo['pasto_id'], inativo['condicao']), (False, None, 'VIVO'))
        self.erro(self.mover(g, [b['id']], p['id']), 409, 'ativos e vivos')
        self.erro(g.patch(f'/api/v4/bovinos/{b["id"]}', {'peso_kg': 300}), 409, 'inativo')
        ativo = self.ok(g.post(f'/api/v4/bovinos/{b["id"]}/reativar', {}))
        self.assertEqual((ativo['ativo'], ativo['situacao_alocacao']), (True, 'PENDENTE'))

    def test_pasto_ocupado_nao_inativa_e_inativo_nao_recebe(self):
        g = self.fazendeiro()
        p, b = self.pasto(g), self.bovino(g)
        self.ok(self.mover(g, [b['id']], p['id']))
        self.erro(g.post(f'/api/v4/pastos/{p["id"]}/inativar', {'motivo': 'Reforma'}), 409, 'transfira')
        self.erro(g.patch(f'/api/v4/pastos/{p["id"]}', {'capacidade': 0}), 400, 'Capacidade')
        vazio = self.pasto(g, 'Piquete 2')
        self.ok(g.post(f'/api/v4/pastos/{vazio["id"]}/inativar', {'motivo': 'Reforma da cerca'}))
        self.erro(self.mover(g, [b['id']], vazio['id']), 409, 'inativo')
        self.ok(g.post(f'/api/v4/pastos/{vazio["id"]}/reativar', {}))
        self.ok(self.mover(g, [b['id']], vazio['id']))

    def test_tipo_de_vacina_e_medicamento(self):
        g = self.fazendeiro()
        v = self.vacina(g)
        self.erro(g.post('/api/v4/tipos-vacina', {'nome': 'aftosa'}), 409, 'Já existe')
        self.ok(g.post(f'/api/v4/tipos-vacina/{v["id"]}/inativar', {'motivo': 'Fora de linha'}))
        b = self.bovino(g)
        self.erro(g.post('/api/v4/vacinacoes/aplicacoes', {'bovino_ids': [b['id']], 'tipo_vacina_id': v['id'],
                                                            'data_aplicacao': dia()}), 409, 'inativa')
        self.ok(g.post('/api/v4/tipos-vacina', {'nome': 'Aftosa'}))                 # nome livre entre ativos
        self.erro(g.post(f'/api/v4/tipos-vacina/{v["id"]}/reativar', {}), 409, 'renomeie')
        m = self.ok(g.post('/api/v4/medicamentos', {'nome': 'Ivermectina 1%', 'unidade_dose': 'mL',
                                                    'carencia_carne_dias': 35}))
        self.ok(g.post(f'/api/v4/medicamentos/{m["id"]}/inativar', {'motivo': 'Lote vencido'}))
        self.erro(g.post('/api/v4/manejos', {'bovino_id': b['id'], 'categoria': 'Vermífugo', 'descricao': 'Dose',
                                             'data_manejo': dia(), 'medicamento_id': m['id'], 'dose': 5}), 409, 'inativo')
        self.assertEqual(self.ok(g.post(f'/api/v4/medicamentos/{m["id"]}/reativar', {}))['ativo'], True)

    def test_fazenda_inativa_bloqueia_operacoes_e_funcionarios(self):
        g = self.fazendeiro()
        f = self.funcionario(g)
        self.ok(g.post('/api/v4/fazenda/inativar', {'motivo': 'Encerramento da temporada'}))
        self.erro(f.get('/api/v4/bovinos'), 401)                         # sessão do funcionário revogada
        self.erro(self.anonimo.post('/api/v4/auth/login', {'email': 'func@fazenda.com', 'senha': SENHA}), 401,
                  'Fazenda inativa')
        self.erro(g.post('/api/v4/pastos', {'nome': 'P', 'capacidade': 1}), 409, 'Fazenda inativa')
        self.ok(g.get('/api/v4/bovinos'))                               # gerente ainda consulta
        self.ok(g.post('/api/v4/fazenda/reativar', {}))
        self.ok(g.post('/api/v4/pastos', {'nome': 'P', 'capacidade': 1}))


class TestExclusaoProibida(BaseAPI):
    def test_delete_recusado_na_api_e_no_banco(self):
        g = self.fazendeiro()
        p, b = self.pasto(g), self.bovino(g)
        self.ok(self.mover(g, [b['id']], p['id']))
        for caminho in (f'/api/v4/bovinos/{b["id"]}', f'/api/v4/pastos/{p["id"]}', '/api/v4/historico',
                        '/api/v4/usuarios/x'):
            self.erro(g.delete(caminho), 405, 'Exclusão definitiva não é permitida')
        con = self.db()
        try:
            for tabela in ('bovinos', 'pastos', 'movimentacoes', 'historico', 'auditoria', 'usuarios', 'fazendas'):
                with self.assertRaises(sqlite3.DatabaseError, msg=tabela):
                    con.execute(f'DELETE FROM {tabela}')
        finally:
            con.close()
        self.assertEqual(self.sql('SELECT count(*) AS n FROM bovinos')[0]['n'], 1)


class TestPermissoes(BaseAPI):
    def test_funcionario_sem_permissao(self):
        g = self.fazendeiro()
        # Etapa 3 (menor privilégio): cadastrar bovino é concedido explicitamente pelo gerente.
        f = self.funcionario(g, permissoes={'bovinos.cadastrar': True})
        b = self.bovino(f)
        self.erro(f.post('/api/v4/pastos', {'nome': 'P', 'capacidade': 2}), 403, 'permissão')
        self.erro(f.post(f'/api/v4/bovinos/{b["id"]}/inativar', {'motivo': 'Teste'}), 403)
        self.erro(f.get('/api/v4/auditoria'), 403)
        self.erro(f.post('/api/v4/convites', {'email': 'x@y.com'}), 403)
        baixa = {'condicao': 'MORTO', 'data_baixa': dia(), 'motivo': 'Picada de cobra'}
        self.erro(f.post(f'/api/v4/bovinos/{b["id"]}/baixa', baixa), 403)    # venda/morte exige permissão específica
        fid = self.usuario_id(f)
        # Etapa 3: venda e morte são permissões separadas (bovinos.venda / bovinos.morte).
        self.ok(g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'bovinos.morte': True}}))
        b2 = self.bovino(f, 'BR-002')
        self.erro(f.post(f'/api/v4/bovinos/{b2["id"]}/baixa', {**baixa, 'condicao': 'VENDIDO'}), 403)
        self.assertEqual(self.ok(f.post(f'/api/v4/bovinos/{b["id"]}/baixa', baixa))['condicao'], 'MORTO')
        self.ok(g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'bovinos.morte': False,
                                                                           'bovinos.cadastrar': False}}))
        self.erro(f.post('/api/v4/bovinos', {'identificacao': 'Z'}), 403)
        self.erro(g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'bovinos.retificar': True}}), 409,
                  'exclusiva do gerente')
        self.erro(g.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'inexistente.x': True}}), 400)
        self.erro(f.put(f'/api/v4/usuarios/{fid}/permissoes', {'permissoes': {'pastos.cadastrar': True}}), 403)
        # 1 concessão inicial (cadastrar) + morte concedida + morte e cadastrar retiradas
        auditoria = self.sql("SELECT count(*) AS n FROM auditoria WHERE entidade='funcionario_permissoes'")[0]['n']
        self.assertEqual(auditoria, 4)

    def test_funcionario_inativo_perde_acesso(self):
        g = self.fazendeiro()
        f = self.funcionario(g)
        fid = self.usuario_id(f)
        self.erro(g.post(f'/api/v4/usuarios/{fid}/inativar', {}), 400, 'Motivo')
        self.ok(g.post(f'/api/v4/usuarios/{fid}/inativar', {'motivo': 'Desligamento'}))
        self.erro(f.get('/api/v4/bovinos'), 401, 'Sessão inválida')           # sessão revogada
        self.erro(self.anonimo.post('/api/v4/auth/login', {'email': 'func@fazenda.com', 'senha': SENHA}), 401,
                  'inativo')
        self.assertEqual(self.sql("SELECT motivo_revogacao FROM sessoes s JOIN usuarios u ON u.id=s.usuario_id "
                                  "WHERE u.email='func@fazenda.com'")[0]['motivo_revogacao'], 'USUARIO_INATIVADO')
        self.erro(g.post(f'/api/v4/usuarios/{self.usuario_id(g)}/inativar', {'motivo': 'x' * 5}), 409, 'próprio')
        self.ok(g.post(f'/api/v4/usuarios/{fid}/reativar', {}))
        self.entrar('func@fazenda.com')


class TestIsolamento(BaseAPI):
    def test_fazendas_nao_enxergam_nem_alteram_dados_umas_das_outras(self):
        a = self.fazendeiro('a@a.com', 'Fazenda A')
        b = self.fazendeiro('b@b.com', 'Fazenda B')
        pa, ba = self.pasto(a), self.bovino(a, 'BR-001')
        pb, bb = self.pasto(b), self.bovino(b, 'BR-001')                  # mesma identificação: permitido
        self.assertEqual(self.ok(b.get('/api/v4/bovinos'))['total'], 1)
        self.erro(b.get(f'/api/v4/bovinos/{ba["id"]}'), 404)
        self.erro(b.patch(f'/api/v4/bovinos/{ba["id"]}', {'peso_kg': 1}), 404)
        self.erro(self.mover(b, [ba['id']], pb['id']), 404)
        self.erro(self.mover(b, [bb['id']], pa['id']), 404)                # pasto de outra fazenda
        self.erro(b.post(f'/api/v4/pastos/{pa["id"]}/inativar', {'motivo': 'invasão'}), 404)
        historico_b = self.ok(b.get('/api/v4/historico'))['itens']
        self.assertTrue(all(h['bovino_id'] in (None, bb['id']) for h in historico_b))
        self.assertEqual(self.ok(a.get('/api/v4/painel/indicadores'))['rebanho']['total_cadastrados'], 1)


class TestVacinacao(BaseAPI):
    def setUp(self):
        super().setUp()
        self.g = self.fazendeiro()
        self.b = self.bovino(self.g, 'BR-1', nascimento='2024-01-15')

    def aplicar(self, vac, data, ids=None):
        return self.g.post('/api/v4/vacinacoes/aplicacoes', {'bovino_ids': ids or [self.b['id']],
                                                              'tipo_vacina_id': vac['id'], 'data_aplicacao': data})

    def test_vacinacao_direta_sem_agendamento(self):
        v = self.vacina(self.g)
        r = self.ok(self.aplicar(v, dia(-1)))
        self.assertEqual((r['vacinacoes'][0]['status'], r['vacinacoes'][0]['numero_dose']), ('APLICADA', 1))
        self.erro(self.aplicar(v, dia(1)), 400, 'posterior')

    def test_vacinacao_agendada(self):
        v = self.vacina(self.g)
        ag = self.ok(self.g.post('/api/v4/vacinacoes/agendamentos', {'bovino_ids': [self.b['id']],
                                                                     'tipo_vacina_id': v['id'], 'data_prevista': dia(5)}))
        vid = ag['vacinacoes'][0]['id']
        self.erro(self.g.post('/api/v4/vacinacoes/agendamentos', {'bovino_ids': [self.b['id']],
                                                                  'tipo_vacina_id': v['id'], 'data_prevista': dia(6)}),
                  409, 'agendamento pendente')
        self.erro(self.g.post('/api/v4/vacinacoes/agendamentos', {'bovino_ids': [self.b['id']],
                                                                  'tipo_vacina_id': v['id'], 'data_prevista': dia(-1)}),
                  400, 'anterior à data atual')
        aplicada = self.ok(self.g.post(f'/api/v4/vacinacoes/{vid}/aplicar', {'data_aplicacao': dia()}))
        self.assertEqual((aplicada['id'], aplicada['status']), (vid, 'APLICADA'))

    def test_aplicacao_direta_cumpre_agendamento_pendente(self):
        v = self.vacina(self.g)
        vid = self.ok(self.g.post('/api/v4/vacinacoes/agendamentos', {
            'bovino_ids': [self.b['id']], 'tipo_vacina_id': v['id'], 'data_prevista': dia(3)}))['vacinacoes'][0]['id']
        r = self.ok(self.aplicar(v, dia()))
        self.assertEqual(r['vacinacoes'][0]['id'], vid)
        self.assertEqual(self.sql('SELECT count(*) AS n FROM vacinacoes')[0]['n'], 1)

    def test_reforco_intervalo_dose_unica_e_duplicidade(self):
        v = self.vacina(self.g, 'Raiva', intervalo_minimo_dias=21, intervalo_reforco_dias=365)
        self.ok(self.aplicar(v, dia(-30)))
        self.erro(self.aplicar(v, dia(-30)), 409, 'já registrada')
        self.erro(self.aplicar(v, dia(-20)), 409, 'Intervalo mínimo')
        reforco = self.ok(self.aplicar(v, dia()))['vacinacoes'][0]
        self.assertEqual(reforco['numero_dose'], 2)
        self.assertIsNotNone(reforco['proxima_dose_em'])
        unica = self.vacina(self.g, 'Brucelose B19', dose_unica=True)
        self.ok(self.aplicar(unica, dia(-2)))
        self.erro(self.aplicar(unica, dia()), 409, 'dose única')
        self.erro(self.g.post('/api/v4/tipos-vacina', {'nome': 'Erro', 'dose_unica': True,
                                                       'intervalo_reforco_dias': 30}), 400, 'dose única')

    def test_criterios_de_sexo_e_idade(self):
        so_femeas = self.ok(self.g.post('/api/v4/tipos-vacina', {'nome': 'Brucelose', 'sexo_indicado': 'Fêmea',
                                                                 'idade_minima_meses': 3, 'idade_maxima_meses': 8}))
        macho = self.bovino(self.g, 'BR-M', sexo='Macho', nascimento=dia(-150))
        self.erro(self.aplicar(so_femeas, dia(), [macho['id']]), 409, 'somente para fêmeas')
        self.erro(self.aplicar(so_femeas, dia(), [self.b['id']]), 409, 'até 8 meses')
        nova = self.bovino(self.g, 'BR-N', nascimento=dia(-30))
        self.erro(self.aplicar(so_femeas, dia(), [nova['id']]), 409, 'idade mínima')

    def test_lote_de_vacinacao_e_atomico(self):
        v = self.vacina(self.g, 'Clostridiose', dose_unica=True)
        outro = self.bovino(self.g, 'BR-2')
        self.ok(self.aplicar(v, dia(-1), [outro['id']]))
        self.erro(self.aplicar(v, dia(), [self.b['id'], outro['id']]), 409, 'dose única')
        self.assertEqual(self.sql("SELECT count(*) AS n FROM vacinacoes WHERE bovino_id=?", self.b['id'])[0]['n'], 0)

    def test_cancelar_anular_e_retificar(self):
        v = self.vacina(self.g)
        ag = self.ok(self.g.post('/api/v4/vacinacoes/agendamentos', {
            'bovino_ids': [self.b['id']], 'tipo_vacina_id': v['id'], 'data_prevista': dia(2)}))['vacinacoes'][0]
        self.ok(self.g.post(f'/api/v4/vacinacoes/{ag["id"]}/cancelar', {'motivo': 'Chuva'}))
        apl = self.ok(self.aplicar(v, dia(-3)))['vacinacoes'][0]
        self.erro(self.g.post(f'/api/v4/vacinacoes/{apl["id"]}/cancelar', {'motivo': 'x' * 4}), 409, 'anuladas')
        corrigida = self.ok(self.g.post(f'/api/v4/vacinacoes/{apl["id"]}/retificar',
                                        {'data_aplicacao': dia(-2), 'motivo': 'Data digitada errada'}))
        self.assertEqual((corrigida['retifica_vacinacao_id'], corrigida['data_aplicacao']), (apl['id'], dia(-2)))
        status = sorted(x['status'] for x in self.ok(self.g.get('/api/v4/vacinacoes'))['itens'])
        self.assertEqual(status, ['ANULADA', 'APLICADA', 'CANCELADA'])


class TestBaixaERetificacao(BaseAPI):
    def setUp(self):
        super().setUp()
        self.g = self.fazendeiro()
        self.p = self.pasto(self.g)
        self.b = self.bovino(self.g)
        self.ok(self.mover(self.g, [self.b['id']], self.p['id']))
        self.v = self.vacina(self.g)
        self.ok(self.g.post('/api/v4/vacinacoes/agendamentos', {'bovino_ids': [self.b['id']],
                                                                'tipo_vacina_id': self.v['id'], 'data_prevista': dia(9)}))

    def test_venda_libera_pasto_e_cancela_agendamentos(self):
        vendido = self.ok(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'VENDIDO', 'data_baixa': dia(), 'motivo': 'Venda para frigorífico'}))
        self.assertEqual((vendido['condicao'], vendido['pasto_id'], vendido['situacao_alocacao'], vendido['ativo']),
                         ('VENDIDO', None, 'NAO_SE_APLICA', True))
        self.assertEqual(self.ok(self.g.get(f'/api/v4/pastos/{self.p["id"]}'))['ocupacao'], 0)
        self.assertEqual(self.ok(self.g.get('/api/v4/vacinacoes?status=CANCELADA'))['total'], 1)
        self.erro(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'MORTO', 'data_baixa': dia(), 'motivo': 'Teste'}), 409, 'já possui baixa')
        eventos = [h['tipo_evento'] for h in self.ok(self.g.get(f'/api/v4/bovinos/{self.b["id"]}/historico'))['itens']]
        self.assertIn('MOVIMENTACAO_SAIDA', eventos)
        self.assertIn('BAIXA_VENDA', eventos)

    def test_morte_com_data_invalida(self):
        self.erro(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'MORTO', 'data_baixa': dia(1), 'motivo': 'Doença'}), 400, 'posterior')
        self.erro(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'MORTO', 'data_baixa': '2020-01-01', 'motivo': 'Doença'}), 400, 'nascimento')
        morto = self.ok(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'MORTO', 'data_baixa': dia(), 'motivo': 'Doença respiratória'}))
        self.assertEqual(morto['condicao'], 'MORTO')

    def test_retificacao_autorizada_pelo_gerente(self):
        f = self.funcionario(self.g)
        self.ok(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'VENDIDO', 'data_baixa': dia(), 'motivo': 'Venda'}))
        pedido = {'campo': 'condicao', 'valor_novo': 'VIVO', 'motivo': 'Venda cancelada pelo comprador'}
        self.erro(f.post(f'/api/v4/bovinos/{self.b["id"]}/retificacoes', pedido), 403)
        self.erro(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/retificacoes', {**pedido, 'motivo': 'curto'}), 400,
                  'mínimo')
        r = self.ok(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/retificacoes', pedido))
        self.assertEqual((r['condicao'], r['situacao_alocacao'], r['data_baixa']), ('VIVO', 'PENDENTE', None))
        self.assertEqual(len(r['retificacoes']), 1)
        self.assertIsNotNone(r['retificacoes'][0]['aplicada_em'])
        # Nova baixa e tentativa de desfazer por edição comum: bloqueada pelo banco.
        self.ok(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/baixa', {
            'condicao': 'MORTO', 'data_baixa': dia(), 'motivo': 'Acidente'}))
        con = self.db()
        try:
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                con.execute("UPDATE bovinos SET condicao='VIVO', data_baixa=NULL, motivo_baixa=NULL WHERE id=?",
                            (self.b['id'],))
            self.assertIn('retificação autorizada', str(cm.exception))
        finally:
            con.close()
        ident = self.ok(self.g.post(f'/api/v4/bovinos/{self.b["id"]}/retificacoes', {
            'campo': 'identificacao', 'valor_novo': 'BR-001-A', 'motivo': 'Brinco substituído após perda'}))
        self.assertEqual(ident['identificacao'], 'BR-001-A')


class TestHistoricoEAuditoria(BaseAPI):
    def test_historico_preservado_e_imutavel(self):
        g = self.fazendeiro()
        p, b = self.pasto(g), self.bovino(g)
        self.ok(self.mover(g, [b['id']], p['id']))
        self.ok(g.patch(f'/api/v4/bovinos/{b["id"]}', {'peso_kg': 350}))
        self.ok(g.post('/api/v4/manejos', {'bovino_id': b['id'], 'categoria': 'Vermífugo',
                                           'descricao': 'Ivermectina 1% 5 mL', 'data_manejo': dia()}))
        self.ok(g.post(f'/api/v4/bovinos/{b["id"]}/inativar', {'motivo': 'Cadastro duplicado'}))
        eventos = [h['tipo_evento'] for h in self.ok(g.get(f'/api/v4/bovinos/{b["id"]}/historico'))['itens']]
        for esperado in ('CADASTRO', 'PRIMEIRA_ALOCACAO', 'CADASTRO_ALTERADO', 'MANEJO', 'MOVIMENTACAO_SAIDA',
                         'CADASTRO_INATIVADO'):
            self.assertIn(esperado, eventos)
        aud = self.ok(g.get(f'/api/v4/auditoria?registro_id={b["id"]}'))['itens']
        self.assertIn('INATIVAR', [a['acao'] for a in aud])
        con = self.db()
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("UPDATE historico SET descricao='adulterado'")
        finally:
            con.close()

    def test_manejo_anulado_permanece_registrado(self):
        g = self.fazendeiro()
        b = self.bovino(g)
        m = self.ok(g.post('/api/v4/manejos', {'bovino_id': b['id'], 'categoria': 'Outro', 'descricao': 'Casqueamento',
                                               'data_manejo': dia()}))
        self.ok(g.post(f'/api/v4/manejos/{m["id"]}/anular', {'motivo': 'Animal errado'}))
        self.erro(g.post(f'/api/v4/manejos/{m["id"]}/anular', {'motivo': 'Animal errado'}), 409, 'já foi anulado')
        self.assertEqual(self.ok(g.get('/api/v4/manejos'))['itens'][0]['status'], 'ANULADO')


class TestCamposNaoPermitidos(BaseAPI):
    def test_campos_arbitrarios_sao_recusados(self):
        g = self.fazendeiro()
        b = self.bovino(g)
        p = self.pasto(g)
        tentativas = [
            ('POST', '/api/v4/bovinos', {'identificacao': 'B9', 'marca': 'X', 'sexo': 'Macho', 'raca': 'R',
                                         'data_nascimento': '2024-01-01', 'peso_kg': 1, 'admin': True}),
            ('POST', '/api/v4/bovinos', {'identificacao': 'B9', 'marca': 'X', 'sexo': 'Macho', 'raca': 'R',
                                         'data_nascimento': '2024-01-01', 'peso_kg': 1, 'condicao': 'MORTO'}),
            ('PATCH', f'/api/v4/bovinos/{b["id"]}', {'fazenda_id': 'outra'}),
            ('PATCH', f'/api/v4/bovinos/{b["id"]}', {'ativo': False}),
            ('PATCH', f'/api/v4/bovinos/{b["id"]}', {'criado_por': 'x'}),
            ('PATCH', f'/api/v4/pastos/{p["id"]}', {'ativo': 0}),
            ('POST', '/api/v4/movimentacoes', {'bovino_ids': [b['id']], 'pasto_destino_id': p['id'], 'motivo': 'ok ok',
                                               'tipo': 'ESTORNO'}),
            ('POST', '/api/v4/auth/cadastro', {'nome': 'N', 'fazenda': 'F', 'email': 'n@n.com', 'senha': SENHA,
                                               'perfil': 'gerente'}),
        ]
        for metodo, caminho, corpo in tentativas:
            with self.subTest(caminho=caminho, corpo=list(corpo)):
                codigo, resp, _ = g.chamar(metodo, caminho, corpo)
                self.assertEqual(codigo, 400, resp)
        atual = self.ok(g.get(f'/api/v4/bovinos/{b["id"]}'))
        self.assertEqual((atual['ativo'], atual['condicao']), (True, 'VIVO'))
        self.erro(g.get('/api/v4/bovinos?ordem=1'), 400, 'Parâmetro de consulta não permitido')


class TestSegurancaHTTP(BaseAPI):
    config_extra = {'login_max_falhas_email': 3, 'tamanho_maximo_corpo': 2048}

    def test_limite_de_tentativas_de_login(self):
        self.fazendeiro()
        for _ in range(3):
            self.erro(self.anonimo.post('/api/v4/auth/login', {'email': 'gerente@fazenda.com', 'senha': 'errada'}),
                      401, 'E-mail ou senha inválidos')
        codigo, corpo, cab = self.anonimo.chamar('POST', '/api/v4/auth/login',
                                                 {'email': 'gerente@fazenda.com', 'senha': SENHA})
        self.assertEqual(codigo, 429, corpo)
        self.assertIn('Muitas tentativas', corpo['error'])
        self.assertIn('Retry-After', cab)

    def test_logout_revoga_sessao(self):
        g = self.fazendeiro()
        self.ok(g.post('/api/v4/auth/logout'))
        self.erro(g.get('/api/v4/bovinos'), 401, 'Sessão inválida')
        self.erro(Cliente(self.base, 'token-falso').get('/api/v4/bovinos'), 401)
        self.erro(self.anonimo.get('/api/v4/bovinos'), 401)

    def test_troca_de_senha_revoga_outras_sessoes(self):
        g1 = self.fazendeiro()
        g2 = self.entrar('gerente@fazenda.com')
        self.erro(g1.post('/api/v4/auth/senha', {'senha_atual': 'errada', 'nova_senha': 'nova-senha-456'}), 400)
        self.ok(g1.post('/api/v4/auth/senha', {'senha_atual': SENHA, 'nova_senha': 'nova-senha-456'}))
        self.ok(g1.get('/api/v4/bovinos'))
        self.erro(g2.get('/api/v4/bovinos'), 401)
        self.entrar('gerente@fazenda.com', 'nova-senha-456')

    def test_tamanho_formato_e_erros_sem_detalhes_internos(self):
        g = self.fazendeiro()
        self.erro(g.chamar('POST', '/api/v4/pastos', {'nome': 'x' * 5000, 'capacidade': 1})[:2], 413, 'muito grande')
        self.erro(g.chamar('POST', '/api/v4/pastos', bruto=b'{nao e json')[:2], 400, 'JSON inválido')
        self.erro(g.chamar('POST', '/api/v4/pastos', bruto=b'[1,2]')[:2], 400, 'objeto JSON')
        self.erro(g.chamar('POST', '/api/v4/pastos', bruto=b'{"nome":"P"}',
                           cabecalhos={'Content-Type': 'text/plain'})[:2], 415)
        self.erro(g.get('/api/v4/nao-existe'), 404, 'não encontrado')
        self.erro(g.chamar('PUT', '/api/v4/bovinos', {})[:2], 405)
        codigo, corpo, cab = g.chamar('GET', '/api/v4/saude')
        self.assertEqual(cab.get('X-Content-Type-Options'), 'nosniff')
        self.assertNotIn('Python', cab.get('Server', ''))
        usuarios = self.ok(g.get('/api/v4/usuarios'))['itens']
        self.assertNotIn('senha_hash', usuarios[0])
        # Erros nativos do SQLite (com nomes de tabelas) nunca chegam ao cliente.
        self.erro(g.post('/api/v4/movimentacoes', {'bovino_ids': ['a'], 'pasto_destino_id': 'b', 'motivo': 'abc'}), 404)

    def test_senhas_e_tokens_nao_sao_gravados_em_claro(self):
        g = self.fazendeiro()
        u = self.sql('SELECT senha_hash FROM usuarios')[0]['senha_hash']
        self.assertNotIn(SENHA, u)
        self.assertTrue(u.startswith('pbkdf2_sha256:'))
        self.assertNotIn(g.token, [s['token_hash'] for s in self.sql('SELECT token_hash FROM sessoes')])


class TestConcorrenciaEArquivos(BaseAPI):
    def test_movimentacoes_simultaneas_nao_excedem_capacidade(self):
        g = self.fazendeiro()
        p = self.pasto(g, capacidade=3)
        ids = [self.bovino(g, f'C{i}')['id'] for i in range(8)]
        resultados = []

        def mover(bid):
            resultados.append(self.mover(g, [bid], p['id'])[0])
        threads = [threading.Thread(target=mover, args=(b,)) for b in ids]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(resultados), [201] * 3 + [409] * 5)
        self.assertEqual(self.ok(g.get(f'/api/v4/pastos/{p["id"]}'))['ocupacao'], 3)

    def test_json_aninhado_e_rotas_do_frontend(self):
        g = self.fazendeiro()
        self.erro(g.chamar('POST', '/api/v4/pastos', bruto=b'[' * 3000 + b']' * 3000)[:2], 400)
        (self.dir / 'index.html').write_text('<!doctype html><title>SPA</title>', encoding='utf-8')
        with urllib.request.urlopen(self.base + '/bovinos/BR-001') as r:      # rota do React -> index.html
            self.assertIn(b'SPA', r.read())
            self.assertEqual(r.headers['X-Frame-Options'], 'DENY')


class TestConvitesEPainel(BaseAPI):
    def test_convite_uso_unico_e_falha_de_envio(self):
        g = self.fazendeiro()
        self.ok(g.post('/api/v4/convites', {'email': 'novo@fazenda.com'}))
        codigo = self.email.mensagens[-1]['corpo'].split('Código de convite: ')[1].split()[0]
        aceite = {'nome': 'Novo', 'email': 'novo@fazenda.com', 'senha': SENHA, 'codigo': codigo}
        self.erro(self.anonimo.post('/api/v4/auth/convites/aceitar', {**aceite, 'codigo': 'errado'}), 400, 'Convite')
        self.ok(self.anonimo.post('/api/v4/auth/convites/aceitar', aceite))
        self.erro(self.anonimo.post('/api/v4/auth/convites/aceitar', aceite), 400, 'Convite inválido')
        self.email.falhar = True
        self.erro(g.post('/api/v4/convites', {'email': 'outro@fazenda.com'}), 502, 'e-mail')
        situacoes = {c['email']: c['situacao'] for c in self.ok(g.get('/api/v4/convites'))['itens']}
        self.assertEqual(situacoes, {'novo@fazenda.com': 'USADO', 'outro@fazenda.com': 'CANCELADO'})

    def test_indicadores_do_painel_com_dados_reais(self):
        g = self.fazendeiro()
        vazio = self.ok(g.get('/api/v4/painel/indicadores'))
        self.assertEqual(vazio['rebanho']['total_cadastrados'], 0)
        p = self.pasto(g, capacidade=2)
        b1, b2, b3 = (self.bovino(g, f'B{i}') for i in range(3))
        self.ok(self.mover(g, [b1['id'], b2['id']], p['id']))
        self.ok(g.post(f'/api/v4/bovinos/{b3["id"]}/baixa', {'condicao': 'MORTO', 'data_baixa': dia(), 'motivo': 'Raio'}))
        v = self.vacina(g, 'Raiva', intervalo_reforco_dias=10)
        self.ok(g.post('/api/v4/vacinacoes/aplicacoes', {'bovino_ids': [b1['id']], 'tipo_vacina_id': v['id'],
                                                         'data_aplicacao': dia(-15)}))
        ind = self.ok(g.get('/api/v4/painel/indicadores'))
        # Etapa 3: nomes dos indicadores alinhados ao painel (grupos disjuntos documentados em 'definicoes').
        self.assertEqual({k: ind['rebanho'][k] for k in ('total_cadastrados', 'ativos', 'alocados', 'mortos')},
                         {'total_cadastrados': 3, 'ativos': 2, 'alocados': 2, 'mortos': 1})
        self.assertEqual((ind['pastos']['taxa_ocupacao'], ind['pastos']['lotados']), (100.0, 1))
        self.assertEqual(ind['vacinacao']['reforcos_vencidos'], 1)
        self.assertEqual(ind['movimentacoes']['alocacoes_ultimos_30_dias'], 2)


if __name__ == '__main__':
    unittest.main()
