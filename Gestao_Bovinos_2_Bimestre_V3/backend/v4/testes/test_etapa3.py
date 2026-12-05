"""Testes de integração da Etapa 3 (servidor HTTP real + banco temporário vazio).

Cobrem: funcionários sem e com acesso, concessão posterior e revogação de acesso,
permissões individuais (menor privilégio), atividades executadas por quem não
tem acesso, central de notificações, isolamento entre propriedades e a
paginação usada pelo frontend.
"""
import unittest

from apoio import SENHA, BaseAPI, Cliente, dia

DIARISTA = {'nome': 'João Diarista', 'funcao': 'Roçada e cercas', 'tipo_vinculo': 'Diarista',
            'telefone': '(65) 99999-0000', 'data_inicio': dia(-10), 'observacoes': 'Contratado por empreitada'}


class BaseEtapa3(BaseAPI):
    config_extra = {'notificacoes_intervalo_segundos': 0}     # pendências recalculadas a cada consulta

    def setUp(self):
        super().setUp()
        self.g = self.fazendeiro()

    def criar_funcionario(self, **dados) -> dict:
        return self.ok(self.g.post('/api/v4/funcionarios', {**DIARISTA, **dados}))

    def aceitar(self, email, nome='Maria') -> Cliente:
        codigo = self.email.mensagens[-1]['corpo'].split('Código de convite: ')[1].split()[0]
        self.ok(self.anonimo.post('/api/v4/auth/convites/aceitar', {'nome': nome, 'email': email, 'senha': SENHA,
                                                                     'codigo': codigo}))
        return self.entrar(email)

    def notificacoes(self, cliente, consulta=''):
        return self.ok(cliente.get(f'/api/v4/notificacoes{consulta}'))

    def tipos(self, cliente, consulta='') -> list[str]:
        return [n['tipo'] for n in self.notificacoes(cliente, consulta)['itens']]


class TestFuncionariosSemAcesso(BaseEtapa3):
    def test_cadastro_sem_email_sem_credenciais_e_sem_convite(self):
        enviados = len(self.email.mensagens)
        f = self.criar_funcionario(cpf='529.982.247-25')
        self.assertFalse(f['acesso_sistema'])
        self.assertIsNone(f['usuario_id'])
        self.assertEqual(f['situacao_acesso'], 'SEM_ACESSO')
        self.assertEqual(f['cpf'], '52998224725')                         # gravado só com dígitos
        self.assertEqual(len(self.email.mensagens), enviados)              # nenhum convite
        self.assertEqual(self.sql('SELECT count(*) AS n FROM usuarios')[0]['n'], 1)   # só o gerente
        self.assertEqual(self.sql('SELECT count(*) AS n FROM convites')[0]['n'], 0)
        # validações
        self.erro(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'cpf': '111.111.111-11'}), 400, 'CPF')
        self.erro(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'cpf': '52998224725'}), 409, 'CPF já cadastrado')
        self.erro(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'acesso_sistema': True}), 400, 'e-mail')
        self.erro(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'data_encerramento': dia(-20)}), 400, 'encerramento')
        self.erro(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'usuario_id': 'x'}), 400)
        self.erro(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'tipo_vinculo': 'Escravo'}), 400)

    def test_atividade_atribuida_e_executada_por_funcionario_sem_acesso(self):
        f = self.criar_funcionario()
        a = self.ok(self.g.post('/api/v4/atividades', {'descricao': 'Consertar cerca do Piquete 2',
                                                       'responsavel_id': f['id'], 'prazo': dia(2)}))
        self.assertEqual((a['responsavel_id'], a['responsavel_nome']), (f['id'], 'João Diarista'))
        # O gerente registra a conclusão: executor (funcionário) x registrador (usuário) separados.
        feito = self.ok(self.g.post(f'/api/v4/atividades/{a["id"]}/concluir',
                                    {'data_execucao': dia(), 'observacao_execucao': 'Trocados 3 mourões'}))
        self.assertEqual(feito['status'], 'CONCLUIDA')
        self.assertEqual(feito['executado_por'], f['id'])
        self.assertEqual(feito['executado_por_nome'], 'João Diarista')
        self.assertEqual(feito['concluida_por'], self.usuario_id(self.g))
        # Lançamento de atividade JÁ realizada (sem distribuição prévia).
        r = self.ok(self.g.post('/api/v4/atividades/realizadas', {
            'descricao': 'Limpeza do bebedouro', 'executado_por': f['id'], 'data_execucao': dia(-1)}))
        self.assertEqual((r['status'], r['executado_por'], r['data_execucao']), ('CONCLUIDA', f['id'], dia(-1)))
        self.erro(self.g.post('/api/v4/atividades/realizadas', {
            'descricao': 'Futuro', 'executado_por': f['id'], 'data_execucao': dia(1)}), 400, 'posterior')
        hist = [h['descricao'] for h in self.ok(self.g.get('/api/v4/historico'))['itens']]
        self.assertTrue(any('executada por João Diarista' in d for d in hist))
        self.assertTrue(any('já realizada por João Diarista' in d for d in hist))

    def test_inativar_funcionario_exige_motivo_e_bloqueia_novas_atividades(self):
        f = self.criar_funcionario()
        self.erro(self.g.post(f'/api/v4/funcionarios/{f["id"]}/inativar', {}), 400, 'Motivo')
        inativo = self.ok(self.g.post(f'/api/v4/funcionarios/{f["id"]}/inativar', {'motivo': 'Fim da empreitada'}))
        self.assertEqual((inativo['ativo'], inativo['data_encerramento']), (False, dia()))
        self.erro(self.g.post('/api/v4/atividades', {'descricao': 'X', 'responsavel_id': f['id']}), 409, 'inativo')
        self.erro(self.g.post(f'/api/v4/funcionarios/{self.funcionario_id(self.g)}/inativar', {'motivo': 'Teste'}),
                  409, 'próprio')
        self.ok(self.g.post(f'/api/v4/funcionarios/{f["id"]}/reativar', {}))
        self.erro(self.g.delete(f'/api/v4/funcionarios/{f["id"]}'), 405)


class TestAcessoAoSistema(BaseEtapa3):
    def test_funcionario_com_acesso_convite_permissoes_e_vinculo(self):
        f = self.criar_funcionario(nome='Maria Vaqueira', tipo_vinculo='CLT', email='maria@fazenda.com',
                                   acesso_sistema=True, permissoes={'bovinos.cadastrar': True,
                                                                    'movimentacoes.registrar': True})
        self.assertEqual(f['situacao_acesso'], 'CONVITE_PENDENTE')
        self.assertEqual(f['convite']['envio'], 'EMAIL')
        self.assertNotIn('codigo', f['convite'])                           # código só segue por e-mail
        self.assertEqual(self.email.mensagens[-1]['para'], 'maria@fazenda.com')
        m = self.aceitar('maria@fazenda.com')
        sessao = self.ok(m.get('/api/v4/auth/sessao'))
        self.assertEqual(sessao['usuario']['funcionario_id'], f['id'])
        efetivas = set(sessao['permissoes'])
        self.assertTrue({'bovinos.cadastrar', 'movimentacoes.registrar'} <= efetivas)
        self.assertNotIn('bovinos.consultar', efetivas)                     # consulta também não é automática
        self.assertFalse({'bovinos.venda', 'bovinos.morte', 'pastos.cadastrar', 'equipe.gerenciar'} & efetivas)
        vinculado = self.ok(self.g.get(f'/api/v4/funcionarios/{f["id"]}'))
        self.assertEqual((vinculado['usuario_id'], vinculado['situacao_acesso']), (sessao['usuario']['id'], 'ATIVO'))
        self.bovino(m)
        self.erro(m.get('/api/v4/funcionarios/' + self.funcionario_id(self.g)), 403)   # dados de outro funcionário

    def test_concessao_posterior_e_revogacao_sem_inativar(self):
        f = self.criar_funcionario()
        self.erro(self.g.post(f'/api/v4/funcionarios/{f["id"]}/acesso/conceder', {}), 400, 'e-mail')
        concedido = self.ok(self.g.post(f'/api/v4/funcionarios/{f["id"]}/acesso/conceder',
                                        {'email': 'joao@fazenda.com'}))
        self.assertTrue(concedido['acesso_sistema'])
        j = self.aceitar('joao@fazenda.com', 'João')
        self.ok(j.get('/api/v4/auth/sessao'))
        # Revogar: sessão encerrada na hora, login recusado, cadastro continua ATIVO.
        self.erro(self.g.post(f'/api/v4/funcionarios/{f["id"]}/acesso/revogar', {}), 400, 'Motivo')
        revogado = self.ok(self.g.post(f'/api/v4/funcionarios/{f["id"]}/acesso/revogar',
                                       {'motivo': 'Passou a trabalhar só em campo'}))
        self.assertEqual((revogado['acesso_sistema'], revogado['ativo']), (False, True))
        self.erro(j.get('/api/v4/auth/sessao'), 401)
        self.erro(self.anonimo.post('/api/v4/auth/login', {'email': 'joao@fazenda.com', 'senha': SENHA}), 401, 'inativo')
        self.assertEqual(self.sql('SELECT motivo_revogacao FROM sessoes s JOIN usuarios u ON u.id=s.usuario_id '
                                  "WHERE u.email='joao@fazenda.com'")[0]['motivo_revogacao'], 'USUARIO_INATIVADO')
        # Continua recebendo atividades mesmo sem acesso.
        self.ok(self.g.post('/api/v4/atividades', {'descricao': 'Tirar leite', 'responsavel_id': f['id']}))
        # Conceder de novo reativa a MESMA conta (mesma senha), sem novo convite.
        enviados = len(self.email.mensagens)
        self.ok(self.g.post(f'/api/v4/funcionarios/{f["id"]}/acesso/conceder', {}))
        self.assertEqual(len(self.email.mensagens), enviados)
        self.ok(self.entrar('joao@fazenda.com').get('/api/v4/auth/sessao'))
        self.erro(self.g.post(f'/api/v4/funcionarios/{self.funcionario_id(self.g)}/acesso/revogar',
                              {'motivo': 'Teste'}), 409, 'próprio')

    def test_revogar_antes_do_aceite_cancela_convite(self):
        f = self.criar_funcionario(email='ana@fazenda.com', acesso_sistema=True)
        codigo = self.email.mensagens[-1]['corpo'].split('Código de convite: ')[1].split()[0]
        self.ok(self.g.post(f'/api/v4/funcionarios/{f["id"]}/acesso/revogar', {'motivo': 'Desistiu'}))
        self.erro(self.anonimo.post('/api/v4/auth/convites/aceitar', {'nome': 'Ana', 'email': 'ana@fazenda.com',
                                                                       'senha': SENHA, 'codigo': codigo}), 400, 'Convite')

    def test_sem_smtp_o_codigo_e_entregue_ao_gerente(self):
        self.app.equipe.enviador = None
        f = self.criar_funcionario(email='pedro@fazenda.com', acesso_sistema=True)
        self.assertEqual(f['convite']['envio'], 'MANUAL')
        self.ok(self.anonimo.post('/api/v4/auth/convites/aceitar', {'nome': 'Pedro', 'email': 'pedro@fazenda.com',
                                                                     'senha': SENHA, 'codigo': f['convite']['codigo']}))
        self.ok(self.entrar('pedro@fazenda.com').get('/api/v4/auth/sessao'))


class TestPermissoesIndividuais(BaseEtapa3):
    def test_menor_privilegio_e_validacao_em_acesso_direto(self):
        f = self.funcionario(self.g)
        sessao = self.ok(f.get('/api/v4/auth/sessao'))
        # Padrão: nenhum módulo operacional, nem consulta — só as próprias atividades e notificações.
        self.assertEqual(set(sessao['permissoes']), {'atividades.concluir', 'notificacoes.consultar'})
        self.erro(f.get('/api/v4/bovinos?q=x'), 403)
        self.erro(f.get('/api/v4/painel/indicadores'), 403)
        self.ok(f.get('/api/v4/atividades'))                               # as próprias atividades
        p = self.pasto(self.g)
        b = self.bovino(self.g)
        for metodo, caminho, corpo in (
                ('post', '/api/v4/bovinos', {'identificacao': 'X'}),
                ('patch', f'/api/v4/bovinos/{b["id"]}', {'peso_kg': 300}),
                ('post', '/api/v4/movimentacoes', {'bovino_ids': [b['id']], 'pasto_destino_id': p['id'], 'motivo': 'x'}),
                ('post', '/api/v4/pastos', {'nome': 'P', 'capacidade': 1}),
                ('post', f'/api/v4/pastos/{p["id"]}/inativar', {'motivo': 'reforma'}),
                ('post', '/api/v4/tipos-vacina', {'nome': 'V'}),
                ('post', '/api/v4/medicamentos', {'nome': 'M'}),
                ('post', '/api/v4/funcionarios', DIARISTA),
                ('get', '/api/v4/historico', None),
                ('get', '/api/v4/pastos', None),
                ('get', '/api/v4/tipos-vacina', None),
                ('get', '/api/v4/movimentacoes', None),
                ('get', '/api/v4/auditoria', None)):
            resposta = getattr(f, metodo)(caminho, corpo) if corpo is not None else getattr(f, metodo)(caminho)
            self.erro(resposta, 403)
        fid = sessao['usuario']['funcionario_id']
        # Gerente concede por módulo; o efeito é imediato (validado no backend).
        catalogo = self.ok(self.g.get('/api/v4/permissoes'))['itens']
        self.assertIn('Movimentações', {c['modulo'] for c in catalogo})
        self.ok(self.g.put(f'/api/v4/funcionarios/{fid}/permissoes', {'permissoes': {
            'movimentacoes.registrar': True, 'movimentacoes.consultar': True}}))
        self.ok(self.mover(f, [b['id']], p['id']))
        self.erro(f.get(f'/api/v4/pastos/{p["id"]}'), 403)                  # consulta de pastos retirada
        self.ok(f.get('/api/v4/pastos'))                                    # lista mínima p/ movimentar continua
        self.erro(self.g.put(f'/api/v4/funcionarios/{fid}/permissoes', {'permissoes': {'equipe.gerenciar': True}}),
                  409, 'exclusiva do gerente')
        self.erro(f.put(f'/api/v4/funcionarios/{fid}/permissoes', {'permissoes': {'pastos.cadastrar': True}}), 403)
        gid = self.funcionario_id(self.g)
        self.erro(self.g.put(f'/api/v4/funcionarios/{gid}/permissoes', {'permissoes': {'bovinos.venda': False}}),
                  409, 'gerente')
        # O funcionário consulta as próprias permissões (para montar os menus), não as de outros.
        self.assertIn('movimentacoes.registrar', self.ok(f.get(f'/api/v4/funcionarios/{fid}/permissoes'))['efetivas'])
        self.erro(f.get(f'/api/v4/funcionarios/{gid}/permissoes'), 403)
        # Alteração de permissões gera notificação para o funcionário.
        self.assertIn('PERMISSOES_ALTERADAS', self.tipos(f))


class TestNotificacoes(BaseEtapa3):
    def test_pendencias_reais_prioridades_leitura_e_resolucao(self):
        self.assertEqual(self.notificacoes(self.g)['itens'], [])            # banco vazio: nenhuma notificação
        p = self.pasto(self.g, capacidade=2)
        b1, b2, b3 = (self.bovino(self.g, f'B{i}') for i in range(3))
        v = self.vacina(self.g, 'Aftosa')
        self.ok(self.g.post('/api/v4/vacinacoes/agendamentos', {'bovino_ids': [b3['id']], 'tipo_vacina_id': v['id'],
                                                                'data_prevista': dia(3)}))
        tipos = self.tipos(self.g)
        self.assertIn('ALOCACAO_PENDENTE', tipos)
        self.assertIn('VACINACAO_PROXIMA', tipos)
        self.ok(self.mover(self.g, [b1['id'], b2['id']], p['id']))
        n = self.notificacoes(self.g)
        tipos = [x['tipo'] for x in n['itens']]
        self.assertIn('PASTO_LOTADO', tipos)
        self.assertNotIn('MOVIMENTACAO_CONCLUIDA', tipos)                   # autor não é notificado do próprio ato
        lotado = next(x for x in n['itens'] if x['tipo'] == 'PASTO_LOTADO')
        self.assertEqual((lotado['prioridade'], lotado['link']), ('ALTA', '/pastos'))
        # Sem duplicidade ao recalcular.
        self.notificacoes(self.g)
        self.assertEqual(self.sql("SELECT count(*) AS n FROM notificacoes WHERE tipo='PASTO_LOTADO'")[0]['n'], 1)
        # Filtros por prioridade e leitura; marcação individual e coletiva.
        altas = self.notificacoes(self.g, '?prioridade=ALTA')['itens']
        self.assertTrue(altas and all(x['prioridade'] == 'ALTA' for x in altas))
        antes = self.ok(self.g.get('/api/v4/notificacoes/contador'))['nao_lidas']
        lida = self.ok(self.g.post(f'/api/v4/notificacoes/{lotado["id"]}/ler', {}))
        self.assertEqual(lida['nao_lidas'], antes - 1)
        self.assertNotIn(lotado['id'], [x['id'] for x in self.notificacoes(self.g, '?leitura=nao_lidas')['itens']])
        self.ok(self.g.post('/api/v4/notificacoes/ler-todas', {}))
        self.assertEqual(self.ok(self.g.get('/api/v4/notificacoes/contador'))['nao_lidas'], 0)
        # Lida x resolvida: a pendência continua aberta até a situação mudar.
        self.assertFalse(next(x for x in self.notificacoes(self.g)['itens'] if x['id'] == lotado['id'])['resolvida'])
        self.ok(self.g.post(f'/api/v4/bovinos/{b1["id"]}/baixa', {'condicao': 'VENDIDO', 'data_baixa': dia(),
                                                                  'motivo': 'Venda para frigorífico'}))
        resolvidas = self.notificacoes(self.g, '?situacao=resolvidas')['itens']
        self.assertIn(lotado['id'], [x['id'] for x in resolvidas])
        self.assertTrue(all(x['resolvida'] for x in resolvidas))

    def test_sem_alertas_para_bovinos_mortos_vendidos_ou_inativos(self):
        v = self.vacina(self.g, 'Raiva')
        b = self.bovino(self.g, 'M1')
        self.ok(self.g.post('/api/v4/vacinacoes/agendamentos', {'bovino_ids': [b['id']], 'tipo_vacina_id': v['id'],
                                                                'data_prevista': dia(2)}))
        self.ok(self.g.post(f'/api/v4/bovinos/{b["id"]}/baixa', {'condicao': 'MORTO', 'data_baixa': dia(),
                                                                 'motivo': 'Picada de cobra'}))
        tipos = self.tipos(self.g)
        self.assertNotIn('VACINACAO_PROXIMA', tipos)
        self.assertNotIn('ALOCACAO_PENDENTE', tipos)
        b2 = self.bovino(self.g, 'I1')
        self.ok(self.g.post(f'/api/v4/bovinos/{b2["id"]}/inativar', {'motivo': 'Lançado em duplicidade'}))
        self.assertNotIn('ALOCACAO_PENDENTE', self.tipos(self.g))

    def test_eventos_atividades_atrasadas_permissoes_e_isolamento(self):
        f = self.funcionario(self.g, permissoes={'bovinos.consultar': True})
        fid = self.funcionario_id(f)
        a = self.ok(self.g.post('/api/v4/atividades', {'descricao': 'Vacinar bezerros', 'responsavel_id': fid,
                                                       'prazo': dia(1)}))
        tipos_f = self.tipos(f)
        self.assertIn('ATIVIDADE_ATRIBUIDA', tipos_f)
        self.assertIn('ATIVIDADE_VENCENDO', tipos_f)
        # Atividade atrasada (prazo vencido) — prioridade alta para o responsável e para o gerente.
        con = self.db()
        try:
            con.execute('UPDATE atividades SET prazo=? WHERE id=?', (dia(-2), a['id']))
            con.commit()
        finally:
            con.close()
        self.assertIn('ATIVIDADE_ATRASADA', self.tipos(f, '?prioridade=ALTA'))
        self.assertIn('ATIVIDADE_ATRASADA', self.tipos(self.g))
        # Morte registrada pelo gerente: o funcionário (com bovinos.consultar) é notificado.
        b = self.bovino(self.g, 'X9')
        self.ok(self.g.post(f'/api/v4/bovinos/{b["id"]}/baixa', {'condicao': 'MORTO', 'data_baixa': dia(),
                                                                 'motivo': 'Doença'}))
        morte = next(x for x in self.notificacoes(f)['itens'] if x['tipo'] == 'BOVINO_MORTE')
        self.assertEqual((morte['prioridade'], morte['link']), ('ALTA', f'/bovinos/{b["id"]}'))
        # Respeito às permissões: sem pastos.consultar não vê pasto lotado; convites são só do gerente.
        p = self.pasto(self.g, capacidade=1)
        self.ok(self.mover(self.g, [self.bovino(self.g, 'L1')['id']], p['id']))
        self.ok(self.g.post('/api/v4/funcionarios', {**DIARISTA, 'email': 'z@fazenda.com', 'acesso_sistema': True}))
        tipos_f, tipos_g = self.tipos(f), self.tipos(self.g)
        self.assertNotIn('PASTO_LOTADO', tipos_f)
        self.assertNotIn('CONVITE_PENDENTE', tipos_f)
        self.assertIn('CONVITE_PENDENTE', tipos_g)
        # Leitura é individual: o gerente ler não marca para o funcionário.
        self.ok(self.g.post('/api/v4/notificacoes/ler-todas', {}))
        self.assertGreater(self.ok(f.get('/api/v4/notificacoes/contador'))['nao_lidas'], 0)
        # Isolamento: outra fazenda não vê nem marca notificações desta.
        outra = self.fazendeiro('dono@outra.com', 'Fazenda Outra')
        self.assertEqual(self.notificacoes(outra)['itens'], [])
        alheia = self.notificacoes(self.g)['itens'][0]['id']
        self.erro(outra.post(f'/api/v4/notificacoes/{alheia}/ler', {}), 404)
        # Sem a permissão de notificações a central é negada.
        self.ok(self.g.put(f'/api/v4/funcionarios/{fid}/permissoes', {'permissoes': {'notificacoes.consultar': False}}))
        self.erro(f.get('/api/v4/notificacoes'), 403)

    def test_movimentacao_concluida_notifica_quem_consulta_movimentacoes(self):
        f = self.funcionario(self.g, permissoes={'movimentacoes.consultar': True})
        p = self.pasto(self.g, capacidade=5)
        ids = [self.bovino(self.g, f'C{i}')['id'] for i in range(3)]
        self.ok(self.mover(self.g, ids, p['id']))                          # coletiva: UMA notificação
        movs = [x for x in self.notificacoes(f)['itens'] if x['tipo'] == 'MOVIMENTACAO_CONCLUIDA']
        self.assertEqual(len(movs), 1)
        self.assertIn('3 bovinos', movs[0]['mensagem'])


class TestIsolamentoEtapa3(BaseEtapa3):
    def test_funcionarios_de_outra_fazenda_inacessiveis(self):
        f = self.criar_funcionario()
        outra = self.fazendeiro('dono@outra.com', 'Fazenda Outra')
        self.erro(outra.get(f'/api/v4/funcionarios/{f["id"]}'), 404)
        self.erro(outra.patch(f'/api/v4/funcionarios/{f["id"]}', {'nome': 'Invasor'}), 404)
        self.erro(outra.post(f'/api/v4/funcionarios/{f["id"]}/acesso/conceder', {'email': 'a@b.com'}), 404)
        self.erro(outra.post('/api/v4/atividades', {'descricao': 'X', 'responsavel_id': f['id']}), 409)
        self.assertEqual([x['nome'] for x in self.ok(outra.get('/api/v4/funcionarios'))['itens']], ['Gerente'])

    def test_paginacao_e_filtros_de_bovinos(self):
        for i in range(7):
            self.bovino(self.g, f'P-{i:02d}', sexo='Macho' if i % 2 else 'Fêmea')
        pagina = self.ok(self.g.get('/api/v4/bovinos?por_pagina=3&pagina=3'))
        self.assertEqual((pagina['total'], pagina['pagina'], [b['identificacao'] for b in pagina['itens']]),
                         (7, 3, ['P-06']))
        self.assertEqual(self.ok(self.g.get('/api/v4/bovinos?sexo=Macho&grupo=rebanho'))['total'], 3)
        self.erro(self.g.get('/api/v4/bovinos?por_pagina=1000'), 400)
        self.erro(self.g.get('/api/v4/bovinos?grupo=todos'), 400)


class TestMensagensCadastrosSanitarios(BaseEtapa3):
    """Mensagens de nome duplicado com a concordância correta (vacina: feminino; medicamento: masculino)."""

    def test_nome_duplicado_de_vacina_e_medicamento(self):
        MOTIVO = {'motivo': 'Substituída'}
        v = self.vacina(self.g, 'Aftosa')
        msg = self.erro(self.g.post('/api/v4/tipos-vacina', {'nome': 'aftosa'}), 409)
        self.assertEqual(msg, 'Já existe uma vacina ativa com este nome')
        outra = self.vacina(self.g, 'Brucelose')
        self.assertEqual(self.erro(self.g.patch(f"/api/v4/tipos-vacina/{outra['id']}", {'nome': 'Aftosa'}), 409),
                         'Já existe uma vacina ativa com este nome')
        self.ok(self.g.post(f"/api/v4/tipos-vacina/{v['id']}/inativar", MOTIVO))
        self.vacina(self.g, 'Aftosa')                                   # nome liberado após a inativação
        self.assertEqual(self.erro(self.g.post(f"/api/v4/tipos-vacina/{v['id']}/reativar", {}), 409),
                         'Já existe uma vacina ativa com este nome; renomeie antes de reativar')

        self.ok(self.g.post('/api/v4/medicamentos', {'nome': 'Ivermectina'}))
        self.assertEqual(self.erro(self.g.post('/api/v4/medicamentos', {'nome': 'IVERMECTINA'}), 409),
                         'Já existe um medicamento ativo com este nome')


if __name__ == '__main__':
    unittest.main()
