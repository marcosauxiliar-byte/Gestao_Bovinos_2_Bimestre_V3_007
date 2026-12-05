"""Tipos de vacina, vacinações (direta ou agendada), medicamentos e manejo.

Regras de vacinação (decisões da Etapa 2):
  * O agendamento prévio NÃO é obrigatório: a aplicação pode ser direta.
    Se houver agendamento pendente da mesma vacina, a aplicação o cumpre.
  * Critérios de aplicação: sexo indicado e faixa de idade (meses) do tipo.
  * Dose única: não permite segunda aplicação.
  * Intervalo mínimo entre doses (intervalo_minimo_dias).
  * Periodicidade (intervalo_reforco_dias): define a próxima dose prevista.
  * Duplicidade: mesma vacina, mesmo animal, mesma data é recusada; no máximo
    um agendamento pendente por animal e vacina.
"""
from __future__ import annotations

from datetime import date, timedelta

from .. import tempo
from ..erros import ErroConflito, ErroNaoEncontrado, ErroValidacao
from ..modelos import CATEGORIAS_MANEJO, SEXOS_VACINA, UNIDADES_DOSE, Contexto, booleanos
from ..repositorios import (RepositorioBovinos, RepositorioManejos, RepositorioMedicamentos, RepositorioTiposVacina,
                            RepositorioVacinacoes)
from ..validacao import MOTIVO, Booleano, Data, Decimal, Escolha, Esquema, Inteiro, ListaIds, Texto
from .base import Servico

_PROIBIDOS_CADASTRO = {'ativo': 'Use as operações de inativar e reativar',
                       'id': 'Campo não permitido nesta operação: id',
                       'fazenda_id': 'Campo não permitido nesta operação: fazenda_id'}

ESQ_TIPO_VACINA = Esquema({
    'nome': Texto('Nome', obrigatorio=True, maximo=80),
    'sexo_indicado': Escolha('Sexo indicado', SEXOS_VACINA),
    'idade_indicada': Texto('Idade indicada', maximo=100),
    'idade_minima_meses': Inteiro('Idade mínima (meses)', minimo=0, maximo=600),
    'idade_maxima_meses': Inteiro('Idade máxima (meses)', minimo=0, maximo=600),
    'intervalo_reforco_dias': Inteiro('Periodicidade do reforço (dias)', minimo=1, maximo=3650),
    'intervalo_minimo_dias': Inteiro('Intervalo mínimo entre doses (dias)', minimo=1, maximo=3650),
    'dose_unica': Booleano('Dose única'),
    'observacoes': Texto('Observações', maximo=500, multilinha=True),
}, _PROIBIDOS_CADASTRO)

ESQ_MEDICAMENTO = Esquema({
    'nome': Texto('Nome', obrigatorio=True, maximo=80),
    'principio_ativo': Texto('Princípio ativo', maximo=100),
    'apresentacao': Texto('Apresentação', maximo=100),
    'unidade_dose': Escolha('Unidade da dose', UNIDADES_DOSE),
    'carencia_carne_dias': Inteiro('Carência para carne (dias)', minimo=0, maximo=3650),
    'carencia_leite_dias': Inteiro('Carência para leite (dias)', minimo=0, maximo=3650),
    'observacoes': Texto('Observações', maximo=500, multilinha=True),
}, _PROIBIDOS_CADASTRO)

_DETALHES_APLICACAO = {
    'dose': Texto('Dose', maximo=40),
    'lote_produto': Texto('Lote do produto', maximo=60),
    'observacoes': Texto('Observações', maximo=500, multilinha=True),
}
ESQ_AGENDAR = Esquema({
    'bovino_ids': ListaIds('Bovinos'),
    'tipo_vacina_id': Texto('Vacina', obrigatorio=True, maximo=64),
    'data_prevista': Data('Data prevista', obrigatorio=True, nao_passada=True),
    'observacoes': Texto('Observações', maximo=500, multilinha=True),
})
ESQ_APLICAR = Esquema({
    'bovino_ids': ListaIds('Bovinos'),
    'tipo_vacina_id': Texto('Vacina', obrigatorio=True, maximo=64),
    'data_aplicacao': Data('Data de aplicação', obrigatorio=True, nao_futura=True),
    **_DETALHES_APLICACAO,
})
ESQ_APLICAR_AGENDADA = Esquema({'data_aplicacao': Data('Data de aplicação', obrigatorio=True, nao_futura=True),
                                **_DETALHES_APLICACAO})
ESQ_RETIFICAR_VACINA = Esquema({'data_aplicacao': Data('Data de aplicação', obrigatorio=True, nao_futura=True),
                                'motivo': Texto('Motivo', obrigatorio=True, minimo=3, maximo=300),
                                **_DETALHES_APLICACAO})

ESQ_MANEJO = Esquema({
    'bovino_id': Texto('Bovino', obrigatorio=True, maximo=64),
    'categoria': Escolha('Categoria', CATEGORIAS_MANEJO, obrigatorio=True),
    'descricao': Texto('Descrição', obrigatorio=True, maximo=500, multilinha=True),
    'data_manejo': Data('Data do manejo', obrigatorio=True, nao_futura=True),
    'medicamento_id': Texto('Medicamento', maximo=64),
    'dose': Decimal('Dose', maximo=100000, casas=3),
    'unidade_dose': Escolha('Unidade da dose', UNIDADES_DOSE),
    'via_aplicacao': Texto('Via de aplicação', maximo=60),
})


class _CadastroSimples(Servico):
    """Criação, edição, inativação e reativação de cadastros com nome único entre os ativos."""
    repositorio = None
    esquema: Esquema = None
    modulo = ''          # prefixo das permissões: <modulo>.consultar/.cadastrar/.editar/.inativar/.reativar
    nome_unico = 'cadastro ativo'   # sujeito com a concordância correta (ex.: 'uma vacina ativa')

    def _validar_regras(self, dados: dict) -> None:
        pass

    def _resp(self, r):
        return booleanos(r, 'ativo', 'dose_unica')

    def listar(self, ctx: Contexto, ativo=None):
        ctx.exigir(f'{self.modulo}.consultar')
        with self.banco.leitura() as con:
            return [self._resp(r) for r in self.repositorio(con).listar(ctx.fazenda_id, ativo)]

    def obter(self, ctx: Contexto, rid):
        ctx.exigir(f'{self.modulo}.consultar')
        with self.banco.leitura() as con:
            return self._resp(self.repositorio(con).exigir(ctx.fazenda_id, rid))

    def criar(self, ctx: Contexto, dados):
        self._escrita(ctx, f'{self.modulo}.cadastrar')
        d = self.esquema.validar(dados)
        self._validar_regras(d)
        with self.banco.transacao() as con:
            repo = self.repositorio(con)
            if repo.nome_em_uso(ctx.fazenda_id, d['nome']):
                raise ErroConflito(f'Já existe {self.nome_unico} com este nome')
            rid = repo.inserir(ctx.fazenda_id, ctx.usuario_id, d)
            return self._resp(repo.obter(ctx.fazenda_id, rid))

    def editar(self, ctx: Contexto, rid, dados):
        self._escrita(ctx, f'{self.modulo}.editar')
        d = self.esquema.validar(dados, parcial=True)
        with self.banco.transacao() as con:
            repo = self.repositorio(con)
            atual = repo.exigir(ctx.fazenda_id, rid)
            if not atual['ativo']:
                raise ErroConflito('Cadastro inativo: reative-o antes de editar')
            self._validar_regras({**atual, **d})
            if 'nome' in d and repo.nome_em_uso(ctx.fazenda_id, d['nome'], ignorar_id=rid):
                raise ErroConflito(f'Já existe {self.nome_unico} com este nome')
            mudancas = {k: v for k, v in d.items() if v != atual[k]}
            if mudancas:
                repo.atualizar(ctx.fazenda_id, rid, ctx.usuario_id, mudancas)
            return self._resp(repo.obter(ctx.fazenda_id, rid))

    def inativar(self, ctx: Contexto, rid, dados):
        self._escrita(ctx, f'{self.modulo}.inativar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            repo = self.repositorio(con)
            if not repo.exigir(ctx.fazenda_id, rid)['ativo']:
                raise ErroConflito('O cadastro já está inativo')
            repo.inativar(ctx.fazenda_id, rid, ctx.usuario_id, d['motivo'])
            return self._resp(repo.obter(ctx.fazenda_id, rid))

    def reativar(self, ctx: Contexto, rid, dados):
        self._escrita(ctx, f'{self.modulo}.reativar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            repo = self.repositorio(con)
            atual = repo.exigir(ctx.fazenda_id, rid)
            if atual['ativo']:
                raise ErroConflito('O cadastro já está ativo')
            if repo.nome_em_uso(ctx.fazenda_id, atual['nome']):
                raise ErroConflito(f'Já existe {self.nome_unico} com este nome; renomeie antes de reativar')
            repo.reativar(ctx.fazenda_id, rid, ctx.usuario_id)
            return self._resp(repo.obter(ctx.fazenda_id, rid))


class ServicoTiposVacina(_CadastroSimples):
    repositorio = RepositorioTiposVacina
    esquema = ESQ_TIPO_VACINA
    modulo = 'vacinas'
    nome_unico = 'uma vacina ativa'

    def _validar_regras(self, d):
        if d.get('idade_minima_meses') is not None and d.get('idade_maxima_meses') is not None \
                and d['idade_minima_meses'] > d['idade_maxima_meses']:
            raise ErroValidacao('A idade mínima não pode ser maior que a idade máxima')
        if d.get('dose_unica') and d.get('intervalo_reforco_dias'):
            raise ErroValidacao('Vacina de dose única não possui periodicidade de reforço')


class ServicoMedicamentos(_CadastroSimples):
    repositorio = RepositorioMedicamentos
    esquema = ESQ_MEDICAMENTO
    modulo = 'medicamentos'
    nome_unico = 'um medicamento ativo'


# ============================================================================ vacinações
class ServicoVacinacoes(Servico):
    def listar(self, ctx: Contexto, filtros: dict) -> list[dict]:
        ctx.exigir('vacinacoes.consultar')
        with self.banco.leitura() as con:
            return RepositorioVacinacoes(con).listar(ctx.fazenda_id, filtros)

    # ---------------------------------------------------------------- regras
    @staticmethod
    def _tipo_ativo(con, ctx, tipo_id) -> dict:
        tipo = RepositorioTiposVacina(con).obter(ctx.fazenda_id, tipo_id)
        if tipo is None:
            raise ErroNaoEncontrado('Tipo de vacina não encontrado')
        if not tipo['ativo']:
            raise ErroConflito(f'A vacina {tipo["nome"]} está inativa')
        return tipo

    @staticmethod
    def _bovino_apto(con, ctx, bovino_id) -> dict:
        b = RepositorioBovinos(con).obter(ctx.fazenda_id, bovino_id)
        if b is None:
            raise ErroNaoEncontrado(f'Bovino não encontrado: {bovino_id}')
        if not b['ativo'] or b['condicao'] != 'VIVO':
            raise ErroConflito(f'Bovino {b["identificacao"]}: somente animais ativos e vivos podem ser vacinados')
        return b

    @staticmethod
    def _criterios(tipo: dict, b: dict, data: str) -> None:
        ident, nome = b['identificacao'], tipo['nome']
        if tipo['sexo_indicado'] in ('Fêmea', 'Macho') and b['sexo'] and b['sexo'] != tipo['sexo_indicado']:
            alvo = 'fêmeas' if tipo['sexo_indicado'] == 'Fêmea' else 'machos'
            raise ErroConflito(f'{nome} é indicada somente para {alvo}; o bovino {ident} é {b["sexo"].lower()}')
        if b['data_nascimento']:
            if data < b['data_nascimento']:
                raise ErroValidacao(f'Bovino {ident}: data anterior ao nascimento')
            meses = tempo.idade_em_meses(date.fromisoformat(b['data_nascimento']), date.fromisoformat(data))
            if tipo['idade_minima_meses'] is not None and meses < tipo['idade_minima_meses']:
                raise ErroConflito(f'{nome} exige idade mínima de {tipo["idade_minima_meses"]} meses; '
                                   f'o bovino {ident} terá {meses} meses em {tempo.formatar_data(data)}')
            if tipo['idade_maxima_meses'] is not None and meses > tipo['idade_maxima_meses']:
                raise ErroConflito(f'{nome} é indicada até {tipo["idade_maxima_meses"]} meses de idade; '
                                   f'o bovino {ident} terá {meses} meses em {tempo.formatar_data(data)}')

    @staticmethod
    def _intervalos(con, tipo: dict, b: dict, data: str, agendamento=False) -> int:
        """Valida dose única, duplicidade e intervalo mínimo. Retorna o número da dose."""
        ident, nome = b['identificacao'], tipo['nome']
        aplicadas = RepositorioVacinacoes(con).datas_aplicadas(b['id'], tipo['id'])
        if tipo['dose_unica'] and aplicadas:
            raise ErroConflito(f'{nome} é dose única e já foi aplicada no bovino {ident} '
                               f'em {tempo.formatar_data(aplicadas[0])}')
        if not agendamento and data in aplicadas:
            raise ErroConflito(f'Aplicação de {nome} já registrada para o bovino {ident} em {tempo.formatar_data(data)}')
        minimo = tipo['intervalo_minimo_dias']
        if minimo and aplicadas:
            alvo = date.fromisoformat(data)
            for anterior in aplicadas:
                distancia = abs((alvo - date.fromisoformat(anterior)).days)
                if distancia < minimo:
                    liberada = date.fromisoformat(anterior) + timedelta(days=minimo)
                    raise ErroConflito(
                        f'Intervalo mínimo entre doses de {nome} é de {minimo} dias: o bovino {ident} recebeu dose em '
                        f'{tempo.formatar_data(anterior)} (próxima permitida a partir de {tempo.formatar_data(liberada)})')
        return sum(1 for a in aplicadas if a < data) + 1

    # ---------------------------------------------------------------- operações
    def agendar(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'vacinacoes.agendar')
        d = ESQ_AGENDAR.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioVacinacoes(con)
            tipo = self._tipo_ativo(con, ctx, d['tipo_vacina_id'])
            ids = []
            for bovino_id in d['bovino_ids']:
                b = self._bovino_apto(con, ctx, bovino_id)
                if repo.pendente(b['id'], tipo['id']):
                    raise ErroConflito(f'Bovino {b["identificacao"]} já possui agendamento pendente de {tipo["nome"]}')
                self._criterios(tipo, b, d['data_prevista'])
                self._intervalos(con, tipo, b, d['data_prevista'], agendamento=True)
                ids.append(repo.inserir(ctx.fazenda_id, {
                    'bovino_id': b['id'], 'tipo_vacina_id': tipo['id'], 'status': 'PENDENTE',
                    'data_prevista': d['data_prevista'], 'observacoes': d.get('observacoes'),
                    'agendado_por': ctx.usuario_id, 'criado_por': ctx.usuario_id, 'atualizado_por': ctx.usuario_id}))
            return {'quantidade': len(ids), 'vacinacoes': [repo.obter(ctx.fazenda_id, v) for v in ids]}

    def aplicar(self, ctx: Contexto, dados) -> dict:
        """Vacinação direta (individual ou coletiva). Cumpre o agendamento pendente, se houver."""
        self._escrita(ctx, 'vacinacoes.aplicar')
        d = ESQ_APLICAR.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioVacinacoes(con)
            tipo = self._tipo_ativo(con, ctx, d['tipo_vacina_id'])
            ids = []
            for bovino_id in d['bovino_ids']:
                b = self._bovino_apto(con, ctx, bovino_id)
                ids.append(self._registrar_aplicacao(con, ctx, tipo, b, d, repo.pendente(b['id'], tipo['id'])))
            return {'quantidade': len(ids), 'vacinacoes': [repo.obter(ctx.fazenda_id, v) for v in ids]}

    def aplicar_agendada(self, ctx: Contexto, vacinacao_id, dados) -> dict:
        self._escrita(ctx, 'vacinacoes.aplicar')
        d = ESQ_APLICAR_AGENDADA.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioVacinacoes(con)
            v = repo.exigir(ctx.fazenda_id, vacinacao_id)
            if v['status'] != 'PENDENTE':
                raise ErroConflito('Somente agendamentos pendentes podem receber aplicação')
            tipo = self._tipo_ativo(con, ctx, v['tipo_vacina_id'])
            b = self._bovino_apto(con, ctx, v['bovino_id'])
            vid = self._registrar_aplicacao(con, ctx, tipo, b, d, repo.pendente(b['id'], tipo['id']))
            return repo.obter(ctx.fazenda_id, vid)

    def _registrar_aplicacao(self, con, ctx, tipo, b, d, pendente, retifica=None) -> str:
        data = d['data_aplicacao']
        self._criterios(tipo, b, data)
        numero = self._intervalos(con, tipo, b, data)
        repo = RepositorioVacinacoes(con)
        detalhes = {k: d.get(k) for k in _DETALHES_APLICACAO}
        if pendente is not None:
            detalhes['observacoes'] = detalhes['observacoes'] or pendente['observacoes']
            repo.atualizar(pendente['id'], ctx.usuario_id, {'status': 'APLICADA', 'data_aplicacao': data,
                                                            'numero_dose': numero, 'aplicado_por': ctx.usuario_id,
                                                            **detalhes})
            return pendente['id']
        return repo.inserir(ctx.fazenda_id, {
            'bovino_id': b['id'], 'tipo_vacina_id': tipo['id'], 'status': 'APLICADA', 'data_aplicacao': data,
            'numero_dose': numero, 'retifica_vacinacao_id': retifica, 'aplicado_por': ctx.usuario_id,
            'criado_por': ctx.usuario_id, 'atualizado_por': ctx.usuario_id, **detalhes})

    def cancelar(self, ctx: Contexto, vacinacao_id, dados) -> dict:
        self._escrita(ctx, 'vacinacoes.cancelar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioVacinacoes(con)
            if repo.exigir(ctx.fazenda_id, vacinacao_id)['status'] != 'PENDENTE':
                raise ErroConflito('Somente agendamentos pendentes podem ser cancelados; aplicações devem ser anuladas')
            repo.atualizar(vacinacao_id, ctx.usuario_id, {'status': 'CANCELADA', 'cancelado_em': tempo.agora_utc(),
                                                          'cancelado_por': ctx.usuario_id,
                                                          'motivo_cancelamento': d['motivo']})
            return repo.obter(ctx.fazenda_id, vacinacao_id)

    def anular(self, ctx: Contexto, vacinacao_id, dados) -> dict:
        self._escrita(ctx, 'vacinacoes.anular')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            self._anular(con, ctx, vacinacao_id, d['motivo'])
            return RepositorioVacinacoes(con).obter(ctx.fazenda_id, vacinacao_id)

    @staticmethod
    def _anular(con, ctx, vacinacao_id, motivo) -> dict:
        repo = RepositorioVacinacoes(con)
        v = repo.exigir(ctx.fazenda_id, vacinacao_id)
        if v['status'] != 'APLICADA':
            raise ErroConflito('Somente aplicações registradas podem ser anuladas')
        repo.atualizar(vacinacao_id, ctx.usuario_id, {'status': 'ANULADA', 'cancelado_em': tempo.agora_utc(),
                                                      'cancelado_por': ctx.usuario_id, 'motivo_cancelamento': motivo})
        return v

    def retificar(self, ctx: Contexto, vacinacao_id, dados) -> dict:
        """Anula a aplicação errada e lança a correta, ligada à anulada (histórico preservado)."""
        self._escrita(ctx, 'vacinacoes.anular', 'vacinacoes.aplicar')
        d = ESQ_RETIFICAR_VACINA.validar(dados)
        with self.banco.transacao() as con:
            v = self._anular(con, ctx, vacinacao_id, f'Retificação: {d["motivo"]}')
            tipo = self._tipo_ativo(con, ctx, v['tipo_vacina_id'])
            b = self._bovino_apto(con, ctx, v['bovino_id'])
            nova = self._registrar_aplicacao(con, ctx, tipo, b, d, None, retifica=vacinacao_id)
            return RepositorioVacinacoes(con).obter(ctx.fazenda_id, nova)


# ============================================================================ manejo
class ServicoManejos(Servico):
    def listar(self, ctx: Contexto, filtros: dict) -> list[dict]:
        ctx.exigir('manejos.consultar')
        with self.banco.leitura() as con:
            return RepositorioManejos(con).listar(ctx.fazenda_id, filtros)

    def registrar(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'manejos.registrar')
        d = ESQ_MANEJO.validar(dados)
        with self.banco.transacao() as con:
            b = RepositorioBovinos(con).obter(ctx.fazenda_id, d['bovino_id'])
            if b is None:
                raise ErroNaoEncontrado('Bovino não encontrado')
            if not b['ativo']:
                raise ErroConflito(f'Bovino {b["identificacao"]}: cadastro inativo não recebe manejo')
            if b['data_nascimento'] and d['data_manejo'] < b['data_nascimento']:
                raise ErroValidacao('A data do manejo não pode ser anterior ao nascimento')
            if b['condicao'] != 'VIVO' and b['data_baixa'] and d['data_manejo'] > b['data_baixa']:
                raise ErroConflito('A data do manejo é posterior à baixa (venda ou morte) do animal')
            if d.get('medicamento_id'):
                med = RepositorioMedicamentos(con).obter(ctx.fazenda_id, d['medicamento_id'])
                if med is None:
                    raise ErroNaoEncontrado('Medicamento não encontrado')
                if not med['ativo']:
                    raise ErroConflito(f'O medicamento {med["nome"]} está inativo')
                d['unidade_dose'] = d.get('unidade_dose') or med['unidade_dose']
            if d.get('dose') is not None and not d.get('unidade_dose'):
                raise ErroValidacao('Informe a unidade da dose')
            repo = RepositorioManejos(con)
            mid = repo.inserir(ctx.fazenda_id, {**d, 'registrado_por': ctx.usuario_id, 'responsavel_email': ctx.email})
            return repo.obter(ctx.fazenda_id, mid)

    def anular(self, ctx: Contexto, manejo_id, dados) -> dict:
        self._escrita(ctx, 'manejos.anular')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioManejos(con)
            m = repo.obter(ctx.fazenda_id, manejo_id)
            if m is None:
                raise ErroNaoEncontrado('Manejo não encontrado')
            if m['status'] != 'REGISTRADO':
                raise ErroConflito('O manejo já foi anulado')
            repo.anular(manejo_id, ctx.usuario_id, d['motivo'])
            return repo.obter(ctx.fazenda_id, manejo_id)
