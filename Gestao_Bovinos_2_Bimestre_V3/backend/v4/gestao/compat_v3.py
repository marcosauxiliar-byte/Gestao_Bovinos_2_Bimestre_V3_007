"""Camada de adaptação: mantém a API da V3 (/api/state, /api/save, /api/batch ...)
funcionando sobre o modelo relacional V4, para que o frontend atual continue
operando sem alteração de layout.

O adaptador NÃO contém regras próprias: traduz o formato antigo (vínculos por
nome, identificação no campo "id") e chama os mesmos serviços da API V4, com as
mesmas validações e permissões. Diferenças intencionais em relação à V3 estão
documentadas em docs/v4/ETAPA2_BACKEND.md (seção "Compatibilidade").
"""
from __future__ import annotations

from . import tempo
from .erros import ErroConflito, ErroNaoEncontrado, ErroValidacao
from .modelos import MSG_PASTO_NA_EDICAO, MSG_PASTO_NO_CADASTRO
from .repositorios import (RepositorioAtividades, RepositorioBovinos, RepositorioFuncionarios, RepositorioHistorico,
                           RepositorioManejos, RepositorioPastos, RepositorioTiposVacina, RepositorioUsuarios,
                           RepositorioVacinacoes)
from .rotas import Roteador
from .servicos.rebanho import ESQ_EDITAR

SITUACAO_V3 = {'VIVO': 'Ativo', 'VENDIDO': 'Vendido', 'MORTO': 'Morto'}
CONDICAO_V4 = {'Vendido': 'VENDIDO', 'Morto': 'MORTO'}
STATUS_VACINA_V3 = {'PENDENTE': 'Pendente', 'APLICADA': 'Em dia', 'CANCELADA': 'Cancelada', 'ANULADA': 'Anulada'}
STATUS_TAREFA_V3 = {'PENDENTE': 'Pendente', 'CONCLUIDA': 'Concluída', 'CANCELADA': 'Cancelada'}
EVENTOS = {
    'CADASTRO': 'Cadastro', 'CADASTRO_ALTERADO': 'Cadastro alterado', 'CADASTRO_INATIVADO': 'Cadastro inativado',
    'CADASTRO_REATIVADO': 'Cadastro reativado', 'PRIMEIRA_ALOCACAO': 'Primeira alocação',
    'MOVIMENTACAO_ALOCACAO': 'Alocação', 'MOVIMENTACAO_TRANSFERENCIA': 'Transferência de pasto',
    'MOVIMENTACAO_SAIDA': 'Saída do pasto', 'MOVIMENTACAO_ESTORNO': 'Estorno de movimentação',
    'BAIXA_VENDA': 'Venda', 'BAIXA_MORTE': 'Morte', 'RETIFICACAO_CONDICAO': 'Retificação de condição',
    'VACINA_AGENDADA': 'Vacina agendada', 'VACINA_APLICADA': 'Vacina aplicada', 'VACINA_CANCELADA': 'Agendamento cancelado',
    'VACINA_ANULADA': 'Aplicação anulada', 'MANEJO': 'Manejo', 'MANEJO_ANULADO': 'Manejo anulado',
    'PASTO_CADASTRADO': 'Pasto cadastrado', 'PASTO_INATIVADO': 'Pasto inativado', 'PASTO_REATIVADO': 'Pasto reativado',
    'VACINA_CADASTRADA': 'Vacina cadastrada', 'VACINA_INATIVADA': 'Vacina inativada',
    'VACINA_REATIVADA': 'Vacina reativada', 'MEDICAMENTO_CADASTRADO': 'Medicamento cadastrado',
    'MEDICAMENTO_INATIVADO': 'Medicamento inativado', 'MEDICAMENTO_REATIVADO': 'Medicamento reativado',
    'ATIVIDADE_CRIADA': 'Tarefa criada', 'ATIVIDADE_CONCLUIDA': 'Tarefa concluída', 'ATIVIDADE_CANCELADA': 'Tarefa cancelada',
}
MOTIVO_TELA_PASTOS = 'Registrado pela tela Pastos'
MOTIVO_FICHA = 'Registrado pela ficha do bovino'


def _exigir_objeto(valor, rotulo='data') -> dict:
    if not isinstance(valor, dict):
        raise ErroValidacao(f'Formato inválido: "{rotulo}" deve ser um objeto')
    return valor


def _somente(dados: dict, permitidos: set) -> None:
    for chave in dados:
        if chave not in permitidos:
            raise ErroValidacao(f'Campo não permitido nesta operação: {chave}')


def _numero(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _sexo_vacina(valor):
    if valor is None or not str(valor).strip():
        return None
    chave = str(valor).strip().casefold()
    if chave in ('fêmea', 'femea', 'fêmeas', 'femeas', 'f'):
        return 'Fêmea'
    if chave in ('macho', 'machos', 'm'):
        return 'Macho'
    if chave in ('ambos', 'todos', 'ambos os sexos'):
        return 'Ambos'
    raise ErroValidacao('Sexo indicado: use Fêmea, Macho ou Ambos')


class AdaptadorV3:
    def __init__(self, app):
        self.app = app

    # ------------------------------------------------------------ resolução de vínculos legados
    def _bovino(self, ctx, identificacao) -> dict:
        if not isinstance(identificacao, (str, int)) or not str(identificacao).strip():
            raise ErroValidacao('Animal inválido')
        with self.app.banco.leitura() as con:
            b = RepositorioBovinos(con).por_identificacao(ctx.fazenda_id, str(identificacao).strip())
        if b is None:
            raise ErroNaoEncontrado(f'Bovino não encontrado: {identificacao}')
        return b

    def _ids_bovinos(self, ctx, identificacoes) -> list[str]:
        if not isinstance(identificacoes, list) or not identificacoes:
            raise ErroValidacao('Seleção inválida')
        if len(set(map(str, identificacoes))) != len(identificacoes):
            raise ErroValidacao('Seleção inválida: itens repetidos')
        return [self._bovino(ctx, i)['id'] for i in identificacoes]

    def _tipo_vacina(self, ctx, nome) -> str:
        with self.app.banco.leitura() as con:
            t = RepositorioTiposVacina(con).por_nome_ativo(ctx.fazenda_id, str(nome or '').strip())
        if t is None:
            raise ErroValidacao('Vacina inválida ou inativa')
        return t['id']

    # ------------------------------------------------------------ estado (GET /api/state)
    def estado(self, ctx) -> dict:
        # Qualquer usuário autenticado recebe o estado, mas só com as coleções que pode consultar.
        f = ctx.fazenda_id
        pode = ctx.pode     # cada coleção só é devolvida a quem pode consultá-la (menor privilégio)
        with self.app.banco.leitura() as con:
            bovinos = RepositorioBovinos(con).listar(f) if pode('bovinos.consultar') else []
            pastos = RepositorioPastos(con).listar(f, ativo=1) if pode('pastos.consultar') else []
            vacinas = RepositorioTiposVacina(con).listar(f, ativo=1) if pode('vacinas.consultar') else []
            vacinacoes = RepositorioVacinacoes(con).listar(f) if pode('vacinacoes.consultar') else []
            historico = RepositorioHistorico(con).listar(f, limite=2000) if pode('historico.consultar') else []
            manejos = RepositorioManejos(con).listar(f, {'status': 'REGISTRADO'}) if pode('manejos.consultar') else []
            if pode('atividades.consultar'):
                atividades = RepositorioAtividades(con).listar(f)
            elif ctx.funcionario_id:
                atividades = RepositorioAtividades(con).listar(f, ctx.funcionario_id)
            else:
                atividades = []
            equipe = (RepositorioUsuarios(con).listar(f, somente_ativos=True)
                      if pode('equipe.gerenciar') or pode('atividades.cadastrar') else [])
        return {
            'bovinos': [{'id': b['identificacao'], 'marca': b['marca'] or '', 'sexo': b['sexo'] or '',
                         'raca': b['raca'] or '', 'peso': _numero(b['peso_kg']) if b['peso_kg'] is not None else '',
                         'nascimento': b['data_nascimento'] or '', 'pasto': b['pasto_nome'] or '',
                         'situacao': SITUACAO_V3[b['condicao']] if b['ativo'] else 'Inativo'} for b in bovinos],
            'pastos': [{'id': p['id'], 'nome': p['nome'], 'capacidade': p['capacidade'], 'tipo': p['tipo'] or ''}
                       for p in pastos],
            'vacinas': [{'id': v['id'], 'nome': v['nome'], 'sexo': v['sexo_indicado'] or '',
                         'idade': v['idade_indicada'] or ''} for v in vacinas],
            'vacinacoes': [{'id': v['id'], 'animal': v['bovino_identificacao'], 'vacina': v['vacina_nome'],
                            'status': STATUS_VACINA_V3[v['status']], 'dataPrevista': v['data_prevista'] or '',
                            'dataAplicacao': v['data_aplicacao'] or ''} for v in vacinacoes],
            'historico': [{'id': h['id'], 'animal': h['bovino_identificacao'] or '',
                           'evento': EVENTOS.get(h['tipo_evento'], h['tipo_evento']), 'descricao': h['descricao'],
                           'data': tempo.para_horario_local(h['ocorrido_em']), 'responsavel': h['responsavel_email'] or ''}
                          for h in historico],
            'tarefas': [{'id': a['id'], 'descricao': a['descricao'], 'responsavel': a['responsavel_email'] or '',
                         'prazo': a['prazo'] or '', 'status': STATUS_TAREFA_V3[a['status']]} for a in atividades],
            'config': [{'id': 'farm', 'nome': ctx.fazenda_nome}],
            'manejo': [{'id': m['id'], 'animal': m['bovino_identificacao'], 'categoria': m['categoria'],
                        'descricao': m['descricao'], 'dataAplicacao': m['data_manejo'],
                        'responsavel': m['responsavel_email'] or ''} for m in manejos],
            'user': {'nome': ctx.nome, 'email': ctx.email, 'role': ctx.perfil},
            'equipe': [{'nome': u['nome'], 'email': u['email'], 'role': u['perfil']} for u in equipe],
        }

    # ------------------------------------------------------------ POST /api/save
    def salvar(self, ctx, corpo) -> dict:
        corpo = _exigir_objeto(corpo, 'corpo')
        _somente(corpo, {'kind', 'data'})
        tipo, dados = corpo.get('kind'), _exigir_objeto(corpo.get('data'))
        acoes = {'bovinos': self._salvar_bovino, 'pastos': self._salvar_pasto, 'vacinas': self._salvar_vacina,
                 'vacinacoes': self._salvar_vacinacao, 'tarefas': self._salvar_tarefa,
                 'movimento': self._salvar_movimento, 'manejo': self._salvar_manejo}
        if tipo not in acoes:
            raise ErroValidacao('Tipo inválido')
        acoes[tipo](ctx, dados)
        return {}

    def _salvar_bovino(self, ctx, d):
        _somente(d, {'id', 'marca', 'sexo', 'raca', 'peso', 'nascimento', 'pasto', 'situacao', 'editar'})
        mapa = {'marca': 'marca', 'sexo': 'sexo', 'raca': 'raca', 'peso': 'peso_kg', 'nascimento': 'data_nascimento'}
        if not d.get('editar'):
            if str(d.get('pasto') or '').strip():
                raise ErroValidacao(MSG_PASTO_NO_CADASTRO)
            if d.get('situacao') not in (None, '', 'Ativo'):
                raise ErroValidacao('Todo bovino novo é cadastrado ativo e na condição Vivo')
            self.app.bovinos.criar(ctx, {'identificacao': d.get('id'),
                                         **{novo: d[antigo] for antigo, novo in mapa.items() if antigo in d}})
            return
        atual = self._bovino(ctx, d.get('id'))
        if 'pasto' in d and str(d['pasto'] or '') != (atual['pasto_nome'] or ''):
            raise ErroConflito(MSG_PASTO_NA_EDICAO)
        situacao_atual = SITUACAO_V3[atual['condicao']] if atual['ativo'] else 'Inativo'
        situacao = d.get('situacao') or situacao_atual
        if situacao not in ('Ativo', 'Vendido', 'Morto', 'Inativo'):
            raise ErroValidacao('Situação inválida')
        alteracoes = {novo: d[antigo] for antigo, novo in mapa.items() if antigo in d}
        if alteracoes:
            # A ficha reenvia todos os campos; só conta como edição o que realmente mudou
            # (assim quem só tem permissão de baixa consegue registrar venda/morte pela ficha).
            normalizados = ESQ_EDITAR.validar(alteracoes, parcial=True)
            alteracoes = {k: v for k, v in normalizados.items() if v != atual[k]}
        with self.app.banco.transacao():      # edição + baixa na mesma transação (atômico)
            if alteracoes:
                self.app.bovinos.editar(ctx, atual['id'], alteracoes)
            if situacao != situacao_atual:
                if situacao_atual == 'Ativo' and situacao in CONDICAO_V4:
                    self.app.bovinos.registrar_baixa(ctx, atual['id'], {
                        'condicao': CONDICAO_V4[situacao], 'data_baixa': tempo.hoje().isoformat(), 'motivo': MOTIVO_FICHA})
                elif situacao_atual in CONDICAO_V4:
                    raise ErroConflito('Desfazer venda ou morte exige retificação autorizada pelo gerente '
                                       '(POST /api/v4/bovinos/{id}/retificacoes)')
                else:
                    raise ErroConflito('Use as operações de inativar e reativar o cadastro')

    def _salvar_pasto(self, ctx, d):
        if 'id' in d:
            raise ErroValidacao('A edição de pasto deve usar PATCH /api/v4/pastos/{id}')
        _somente(d, {'nome', 'capacidade', 'tipo'})
        self.app.pastos.criar(ctx, d)

    def _salvar_vacina(self, ctx, d):
        if 'id' in d:
            raise ErroValidacao('A edição de vacina deve usar PATCH /api/v4/tipos-vacina/{id}')
        _somente(d, {'nome', 'sexo', 'idade'})
        self.app.tipos_vacina.criar(ctx, {'nome': d.get('nome'), 'sexo_indicado': _sexo_vacina(d.get('sexo')),
                                          'idade_indicada': d.get('idade')})

    def _salvar_vacinacao(self, ctx, d):
        if d.get('id'):
            _somente(d, {'id', 'dataAplicacao'})
            self.app.vacinacoes.aplicar_agendada(ctx, d['id'], {'data_aplicacao': d.get('dataAplicacao')})
            return
        _somente(d, {'animal', 'vacina', 'dataPrevista'})
        self.app.vacinacoes.agendar(ctx, {'bovino_ids': [self._bovino(ctx, d.get('animal'))['id']],
                                          'tipo_vacina_id': self._tipo_vacina(ctx, d.get('vacina')),
                                          'data_prevista': d.get('dataPrevista')})

    def _salvar_tarefa(self, ctx, d):
        if d.get('concluir'):
            _somente(d, {'id', 'concluir'})
            if not d.get('id'):
                raise ErroValidacao('Tarefa inválida')
            self.app.atividades.concluir(ctx, str(d['id']), {})
            return
        _somente(d, {'descricao', 'responsavel', 'prazo'})
        email = str(d.get('responsavel') or '').strip().lower()
        with self.app.banco.leitura() as con:
            func = next((x for x in RepositorioFuncionarios(con).listar(ctx.fazenda_id, ativo=1)
                         if email and (x['email'] or '').lower() == email), None)
        if func is None:
            raise ErroValidacao('Responsável inválido')
        self.app.atividades.criar(ctx, {'descricao': d.get('descricao'), 'responsavel_id': func['id'],
                                        'prazo': d.get('prazo')})

    def _salvar_movimento(self, ctx, d):
        _somente(d, {'animal', 'pasto'})
        self.app.movimentacoes.movimentar(ctx, {'bovino_ids': [self._bovino(ctx, d.get('animal'))['id']],
                                                'pasto_destino_id': d.get('pasto'), 'motivo': MOTIVO_TELA_PASTOS})

    def _salvar_manejo(self, ctx, d):
        _somente(d, {'animal', 'categoria', 'descricao', 'dataAplicacao'})
        self.app.manejos.registrar(ctx, {'bovino_id': self._bovino(ctx, d.get('animal'))['id'],
                                         'categoria': d.get('categoria'), 'descricao': d.get('descricao'),
                                         'data_manejo': d.get('dataAplicacao')})

    # ------------------------------------------------------------ POST /api/batch
    def lote(self, ctx, corpo) -> dict:
        corpo = _exigir_objeto(corpo, 'corpo')
        _somente(corpo, {'kind', 'ids', 'data'})
        tipo, dados = corpo.get('kind'), _exigir_objeto(corpo.get('data'))
        if tipo not in ('movimento', 'agendar', 'vacinar'):
            raise ErroValidacao('Operação inválida')
        ids = self._ids_bovinos(ctx, corpo.get('ids'))
        if tipo == 'movimento':
            _somente(dados, {'pasto'})
            self.app.movimentacoes.movimentar(ctx, {'bovino_ids': ids, 'pasto_destino_id': dados.get('pasto'),
                                                    'motivo': MOTIVO_TELA_PASTOS})
        elif tipo == 'agendar':
            _somente(dados, {'vacina', 'dataPrevista'})
            self.app.vacinacoes.agendar(ctx, {'bovino_ids': ids, 'tipo_vacina_id': self._tipo_vacina(ctx, dados.get('vacina')),
                                              'data_prevista': dados.get('dataPrevista')})
        else:
            _somente(dados, {'vacina', 'dataAplicacao'})
            self.app.vacinacoes.aplicar(ctx, {'bovino_ids': ids, 'tipo_vacina_id': self._tipo_vacina(ctx, dados.get('vacina')),
                                              'data_aplicacao': dados.get('dataAplicacao')})
        return {}


def registrar(r: Roteador, app) -> None:
    a = AdaptadorV3(app)
    auth = app.autenticacao

    def login(q):
        resultado = auth.login(q.corpo, q.ip)
        return {'token': resultado['token']}

    def cadastro(q):
        auth.cadastrar_fazendeiro(q.corpo, q.ip)
        return {}

    def aceite(q):
        auth.aceitar_convite(q.corpo, q.ip)
        return {}

    r.adicionar('POST', '/api/register', cadastro, autenticada=False)
    r.adicionar('POST', '/api/join', aceite, autenticada=False)
    r.adicionar('POST', '/api/login', login, autenticada=False)
    r.adicionar('POST', '/api/logout', lambda q, c: auth.logout(c))
    r.adicionar('GET', '/api/state', lambda q, c: a.estado(c))
    r.adicionar('POST', '/api/invite', lambda q, c: (app.equipe.convidar(c, q.corpo), {})[1])
    r.adicionar('POST', '/api/save', lambda q, c: a.salvar(c, q.corpo))
    r.adicionar('POST', '/api/batch', lambda q, c: a.lote(c, q.corpo))
