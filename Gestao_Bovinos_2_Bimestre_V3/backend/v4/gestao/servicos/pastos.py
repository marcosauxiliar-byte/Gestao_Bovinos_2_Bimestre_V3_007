"""Pastos e Movimentação de Pastos (alocação inicial, transferências e estorno).

A movimentação é o ÚNICO caminho para alterar o pasto de um bovino: o serviço
insere a linha em `movimentacoes` e o trigger tr_mov_aplicar atualiza o bovino
e registra o histórico (PRIMEIRA_ALOCACAO na primeira entrada em pasto).
"""
from __future__ import annotations

from .. import tempo
from ..erros import ErroConflito, ErroNaoEncontrado, ErroValidacao
from ..modelos import TIPOS_PASTO, Contexto, booleanos
from ..repositorios import RepositorioBovinos, RepositorioMovimentacoes, RepositorioPastos
from ..seguranca import novo_id
from ..validacao import MOTIVO, Data, Decimal, Escolha, Esquema, Inteiro, ListaIds, Texto
from .base import Servico
from .notificacoes import notificar_movimentacao

_CAMPOS_PASTO = {
    'nome': Texto('Nome', obrigatorio=True, maximo=60),
    'tipo': Escolha('Tipo', TIPOS_PASTO),
    'capacidade': Inteiro('Capacidade', obrigatorio=True, minimo=1, maximo=100000),
    'area_ha': Decimal('Área (ha)', maximo=1_000_000),
    'observacoes': Texto('Observações', maximo=500, multilinha=True),
}
_PROIBIDOS_PASTO = {'ativo': 'Use as operações de inativar/reativar', 'fazenda_id': 'Campo não permitido: fazenda_id',
                    'id': 'Campo não permitido nesta operação: id'}
ESQ_PASTO = Esquema(_CAMPOS_PASTO, _PROIBIDOS_PASTO)

ESQ_MOVER = Esquema({
    'bovino_ids': ListaIds('Bovinos', obrigatorio=True),
    'pasto_destino_id': Texto('Pasto de destino', obrigatorio=True, maximo=64),
    'data_movimentacao': Data('Data da movimentação', nao_futura=True),
    'motivo': Texto('Motivo', obrigatorio=True, minimo=3, maximo=300),
})


def _pasto_resposta(p: dict) -> dict:
    p = booleanos(dict(p), 'ativo')
    if 'ocupacao' in p:
        p['vagas'] = max(p['capacidade'] - p['ocupacao'], 0)
        p['taxa_ocupacao'] = round(100 * p['ocupacao'] / p['capacidade'], 1) if p['capacidade'] else 0
    return p


class ServicoPastos(Servico):
    def listar(self, ctx: Contexto, ativo=None) -> list[dict]:
        ctx.exigir_algum('pastos.consultar', 'movimentacoes.registrar')
        with self.banco.leitura() as con:
            return [_pasto_resposta(p) for p in RepositorioPastos(con).listar_com_ocupacao(ctx.fazenda_id, ativo)]

    def obter(self, ctx: Contexto, pasto_id) -> dict:
        ctx.exigir('pastos.consultar')
        with self.banco.leitura() as con:
            repo = RepositorioPastos(con)
            p = repo.exigir(ctx.fazenda_id, pasto_id)
            p['ocupacao'] = repo.ocupacao(pasto_id)
            return _pasto_resposta(p)

    def criar(self, ctx: Contexto, dados) -> dict:
        self._escrita(ctx, 'pastos.cadastrar')
        d = ESQ_PASTO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioPastos(con)
            if repo.nome_em_uso(ctx.fazenda_id, d['nome']):
                raise ErroConflito('Já existe um pasto ativo com este nome')
            pasto_id = repo.inserir(ctx.fazenda_id, ctx.usuario_id, d)
            return self.obter(ctx, pasto_id)

    def editar(self, ctx: Contexto, pasto_id, dados) -> dict:
        self._escrita(ctx, 'pastos.editar')
        d = ESQ_PASTO.validar(dados, parcial=True)
        with self.banco.transacao() as con:
            repo = RepositorioPastos(con)
            atual = repo.exigir(ctx.fazenda_id, pasto_id)
            if not atual['ativo']:
                raise ErroConflito('Pasto inativo: reative-o antes de editar')
            if 'nome' in d and repo.nome_em_uso(ctx.fazenda_id, d['nome'], ignorar_id=pasto_id):
                raise ErroConflito('Já existe um pasto ativo com este nome')
            ocupacao = repo.ocupacao(pasto_id)
            if 'capacidade' in d and d['capacidade'] < ocupacao:
                raise ErroConflito(f'A capacidade não pode ser menor que a ocupação atual ({ocupacao} animais)')
            mudancas = {k: v for k, v in d.items() if v != atual[k]}
            if mudancas:
                repo.atualizar(ctx.fazenda_id, pasto_id, ctx.usuario_id, mudancas)
            return self.obter(ctx, pasto_id)

    def inativar(self, ctx: Contexto, pasto_id, dados) -> dict:
        self._escrita(ctx, 'pastos.inativar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioPastos(con)
            atual = repo.exigir(ctx.fazenda_id, pasto_id)
            if not atual['ativo']:
                raise ErroConflito('O pasto já está inativo')
            ocupacao = repo.ocupacao(pasto_id)
            if ocupacao:
                raise ErroConflito(f'O pasto possui {ocupacao} animal(is) alocado(s); transfira-os antes de inativar')
            repo.inativar(ctx.fazenda_id, pasto_id, ctx.usuario_id, d['motivo'])
            return self.obter(ctx, pasto_id)

    def reativar(self, ctx: Contexto, pasto_id, dados) -> dict:
        self._escrita(ctx, 'pastos.reativar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioPastos(con)
            atual = repo.exigir(ctx.fazenda_id, pasto_id)
            if atual['ativo']:
                raise ErroConflito('O pasto já está ativo')
            if repo.nome_em_uso(ctx.fazenda_id, atual['nome']):
                raise ErroConflito('Já existe outro pasto ativo com este nome; renomeie-o antes de reativar')
            repo.reativar(ctx.fazenda_id, pasto_id, ctx.usuario_id)
            return self.obter(ctx, pasto_id)


class ServicoMovimentacoes(Servico):
    def listar(self, ctx: Contexto, filtros: dict) -> list[dict]:
        ctx.exigir('movimentacoes.consultar')
        with self.banco.leitura() as con:
            return RepositorioMovimentacoes(con).listar(ctx.fazenda_id, filtros)

    def movimentar(self, ctx: Contexto, dados) -> dict:
        """Alocação inicial e/ou transferência de um ou vários animais (atômico)."""
        self._escrita(ctx, 'movimentacoes.registrar')
        d = ESQ_MOVER.validar(dados)
        data_mov = d.get('data_movimentacao') or tempo.hoje().isoformat()
        with self.banco.transacao() as con:
            pastos, bovinos, movs = RepositorioPastos(con), RepositorioBovinos(con), RepositorioMovimentacoes(con)
            destino = pastos.obter(ctx.fazenda_id, d['pasto_destino_id'])
            if destino is None:
                raise ErroNaoEncontrado('Pasto de destino não encontrado')
            if not destino['ativo']:
                raise ErroConflito(f'O pasto {destino["nome"]} está inativo e não pode receber animais')
            selecionados = []
            for bovino_id in d['bovino_ids']:
                b = bovinos.obter(ctx.fazenda_id, bovino_id)
                if b is None:
                    raise ErroNaoEncontrado(f'Bovino não encontrado: {bovino_id}')
                if not b['ativo'] or b['condicao'] != 'VIVO':
                    raise ErroConflito(f'Bovino {b["identificacao"]}: somente animais ativos e vivos podem ser movimentados')
                if b['pasto_id'] == destino['id']:
                    raise ErroConflito(f'Bovino {b["identificacao"]} já está no pasto {destino["nome"]}')
                if b['data_nascimento'] and data_mov < b['data_nascimento']:
                    raise ErroValidacao(f'Bovino {b["identificacao"]}: data da movimentação anterior ao nascimento')
                selecionados.append(b)
            vagas = destino['capacidade'] - pastos.ocupacao(destino['id'])
            if len(selecionados) > vagas:
                raise ErroConflito(f'Capacidade insuficiente no pasto {destino["nome"]}: {max(vagas, 0)} vaga(s) '
                                   f'para {len(selecionados)} animal(is). Nenhum animal foi movimentado.')
            lote_id = novo_id() if len(selecionados) > 1 else None   # agrupa a operação coletiva
            ids = []
            for b in selecionados:
                ids.append(movs.inserir(ctx.fazenda_id, {
                    'bovino_id': b['id'], 'tipo': 'ALOCACAO' if b['pasto_id'] is None else 'TRANSFERENCIA',
                    'pasto_origem_id': b['pasto_id'], 'pasto_destino_id': destino['id'], 'lote_id': lote_id,
                    'motivo': d['motivo'], 'data_movimentacao': data_mov, 'registrado_por': ctx.usuario_id}))
            notificar_movimentacao(con, ctx, destino, selecionados, lote_id or ids[0], d['motivo'])
            return {'lote_id': lote_id, 'quantidade': len(ids),
                    'movimentacoes': [movs.obter(ctx.fazenda_id, m) for m in ids]}

    def estornar(self, ctx: Contexto, mov_id, dados) -> dict:
        self._escrita(ctx, 'movimentacoes.estornar')
        d = MOTIVO.validar(dados)
        with self.banco.transacao() as con:
            movs = RepositorioMovimentacoes(con)
            m = movs.obter(ctx.fazenda_id, mov_id)
            if m is None:
                raise ErroNaoEncontrado('Movimentação não encontrada')
            if m['tipo'] in ('ESTORNO', 'MIGRACAO'):
                raise ErroConflito('Estornos e posições migradas da V3 não podem ser estornados')
            if movs.ja_estornada(mov_id):
                raise ErroConflito('Esta movimentação já foi estornada')
            if movs.ultima_do_bovino(m['bovino_id']) != mov_id:
                raise ErroConflito('Somente a última movimentação do animal pode ser estornada')
            novo = movs.inserir(ctx.fazenda_id, {
                'bovino_id': m['bovino_id'], 'tipo': 'ESTORNO', 'pasto_origem_id': m['pasto_destino_id'],
                'pasto_destino_id': m['pasto_origem_id'], 'movimentacao_estornada_id': mov_id,
                'motivo': d['motivo'], 'data_movimentacao': tempo.hoje().isoformat(), 'registrado_por': ctx.usuario_id})
            return movs.obter(ctx.fazenda_id, novo)


def registrar_saida_do_pasto(con, ctx: Contexto, bovino: dict, motivo: str) -> None:
    """Libera a vaga antes de venda, morte ou inativação (mesma transação)."""
    if bovino['pasto_id'] is None:
        return
    RepositorioMovimentacoes(con).inserir(ctx.fazenda_id, {
        'bovino_id': bovino['id'], 'tipo': 'SAIDA', 'pasto_origem_id': bovino['pasto_id'], 'pasto_destino_id': None,
        'motivo': motivo, 'data_movimentacao': tempo.hoje().isoformat(), 'registrado_por': ctx.usuario_id})
