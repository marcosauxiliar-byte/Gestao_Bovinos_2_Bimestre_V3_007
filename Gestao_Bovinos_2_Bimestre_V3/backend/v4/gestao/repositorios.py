"""Acesso a dados (SQL). Toda consulta é filtrada pela fazenda do usuário.

Nomes de colunas vêm sempre do código (esquemas de validação), nunca do
cliente; valores são sempre parâmetros (?), nunca concatenados.
"""
from __future__ import annotations

import json
import re
import sqlite3

from . import tempo
from .erros import ErroNaoEncontrado
from .seguranca import novo_id

_RE_COLUNA = re.compile(r'^[a-z_]+$')


def _colunas_seguras(colunas) -> None:
    for c in colunas:
        if not _RE_COLUNA.match(c):
            raise ValueError(f'coluna inválida: {c!r}')


class Repositorio:
    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def _um(self, sql, *p) -> dict | None:
        r = self.con.execute(sql, p).fetchone()
        return dict(r) if r else None

    def _todos(self, sql, *p) -> list[dict]:
        return [dict(r) for r in self.con.execute(sql, p)]

    def _valor(self, sql, *p):
        r = self.con.execute(sql, p).fetchone()
        return r[0] if r else None

    def _inserir(self, tabela: str, dados: dict) -> None:
        _colunas_seguras(dados)
        colunas = ', '.join(dados)
        marcas = ', '.join('?' for _ in dados)
        self.con.execute(f'INSERT INTO {tabela} ({colunas}) VALUES ({marcas})', tuple(dados.values()))


class RepositorioCadastro(Repositorio):
    """Cadastros com ativação/inativação (pastos, tipos de vacina, medicamentos)."""
    tabela = ''
    rotulo = 'Registro'

    def obter(self, fazenda_id, registro_id) -> dict | None:
        return self._um(f'SELECT * FROM {self.tabela} WHERE fazenda_id=? AND id=?', fazenda_id, registro_id)

    def exigir(self, fazenda_id, registro_id) -> dict:
        r = self.obter(fazenda_id, registro_id)
        if r is None:
            raise ErroNaoEncontrado(f'{self.rotulo} não encontrado')
        return r

    def listar(self, fazenda_id, ativo: int | None = None) -> list[dict]:
        if ativo is None:
            return self._todos(f'SELECT * FROM {self.tabela} WHERE fazenda_id=? ORDER BY nome', fazenda_id)
        return self._todos(f'SELECT * FROM {self.tabela} WHERE fazenda_id=? AND ativo=? ORDER BY nome', fazenda_id, ativo)

    def inserir(self, fazenda_id, usuario_id, dados: dict) -> str:
        rid = novo_id()
        self._inserir(self.tabela, {'id': rid, 'fazenda_id': fazenda_id, **dados,
                                    'criado_por': usuario_id, 'atualizado_por': usuario_id})
        return rid

    def atualizar(self, fazenda_id, registro_id, usuario_id, campos: dict) -> None:
        _colunas_seguras(campos)
        sets = ', '.join(f'{c}=?' for c in campos)
        self.con.execute(f'UPDATE {self.tabela} SET {sets}, atualizado_em=?, atualizado_por=? '
                         'WHERE fazenda_id=? AND id=?',
                         (*campos.values(), tempo.agora_utc(), usuario_id, fazenda_id, registro_id))

    def inativar(self, fazenda_id, registro_id, usuario_id, motivo) -> None:
        agora = tempo.agora_utc()
        self.con.execute(f'UPDATE {self.tabela} SET ativo=0, inativado_em=?, inativado_por=?, motivo_inativacao=?, '
                         'atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (agora, usuario_id, motivo, agora, usuario_id, fazenda_id, registro_id))

    def reativar(self, fazenda_id, registro_id, usuario_id) -> None:
        self.con.execute(f'UPDATE {self.tabela} SET ativo=1, inativado_em=NULL, inativado_por=NULL, '
                         'motivo_inativacao=NULL, atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (tempo.agora_utc(), usuario_id, fazenda_id, registro_id))

    def nome_em_uso(self, fazenda_id, nome, ignorar_id=None) -> bool:
        return self._valor(f'SELECT 1 FROM {self.tabela} WHERE fazenda_id=? AND ativo=1 AND nome=? COLLATE NOCASE '
                           'AND id IS NOT ?', fazenda_id, nome, ignorar_id) is not None


# --------------------------------------------------------------------- fazenda, usuários
class RepositorioFazendas(Repositorio):
    def obter(self, fazenda_id):
        return self._um('SELECT id, nome, ativo, inativado_em, motivo_inativacao, criado_em FROM fazendas WHERE id=?',
                        fazenda_id)

    def inserir(self, nome) -> str:
        fid = novo_id()
        self._inserir('fazendas', {'id': fid, 'nome': nome})
        return fid

    def atualizar_nome(self, fazenda_id, nome, usuario_id):
        self.con.execute('UPDATE fazendas SET nome=?, atualizado_em=?, atualizado_por=? WHERE id=?',
                         (nome, tempo.agora_utc(), usuario_id, fazenda_id))

    def definir_ativo(self, fazenda_id, ativo: bool, usuario_id, motivo=None):
        agora = tempo.agora_utc()
        if ativo:
            self.con.execute('UPDATE fazendas SET ativo=1, inativado_em=NULL, inativado_por=NULL, motivo_inativacao=NULL, '
                             'atualizado_em=?, atualizado_por=? WHERE id=?', (agora, usuario_id, fazenda_id))
        else:
            self.con.execute('UPDATE fazendas SET ativo=0, inativado_em=?, inativado_por=?, motivo_inativacao=?, '
                             'atualizado_em=?, atualizado_por=? WHERE id=?',
                             (agora, usuario_id, motivo, agora, usuario_id, fazenda_id))


class RepositorioUsuarios(Repositorio):
    COLUNAS_PUBLICAS = ('id, fazenda_id, email, nome, perfil, ativo, inativado_em, motivo_inativacao, '
                        'ultimo_login_em, criado_em')

    def por_email(self, email):
        return self._um('SELECT u.*, f.ativo AS fazenda_ativa FROM usuarios u JOIN fazendas f ON f.id=u.fazenda_id '
                        'WHERE u.email=?', email)

    def email_existe(self, email) -> bool:
        return self._valor('SELECT 1 FROM usuarios WHERE email=?', email) is not None

    def obter(self, fazenda_id, usuario_id):
        return self._um(f'SELECT {self.COLUNAS_PUBLICAS} FROM usuarios WHERE fazenda_id=? AND id=?',
                        fazenda_id, usuario_id)

    def exigir(self, fazenda_id, usuario_id):
        u = self.obter(fazenda_id, usuario_id)
        if u is None:
            raise ErroNaoEncontrado('Usuário não encontrado')
        return u

    def senha_hash(self, usuario_id):
        return self._valor('SELECT senha_hash FROM usuarios WHERE id=?', usuario_id)

    def listar(self, fazenda_id, somente_ativos=False):
        filtro = ' AND ativo=1' if somente_ativos else ''
        return self._todos(f'SELECT {self.COLUNAS_PUBLICAS} FROM usuarios WHERE fazenda_id=?{filtro} '
                           'ORDER BY perfil DESC, nome', fazenda_id)

    def inserir(self, fazenda_id, email, nome, senha_hash, perfil, criado_por=None) -> str:
        uid = novo_id()
        self._inserir('usuarios', {'id': uid, 'fazenda_id': fazenda_id, 'email': email, 'nome': nome,
                                   'senha_hash': senha_hash, 'perfil': perfil, 'criado_por': criado_por})
        return uid

    def registrar_login(self, usuario_id):
        self.con.execute('UPDATE usuarios SET ultimo_login_em=? WHERE id=?', (tempo.agora_utc(), usuario_id))

    def alterar_senha(self, usuario_id, senha_hash):
        self.con.execute('UPDATE usuarios SET senha_hash=?, atualizado_em=?, atualizado_por=? WHERE id=?',
                         (senha_hash, tempo.agora_utc(), usuario_id, usuario_id))

    def definir_ativo(self, fazenda_id, usuario_id, ativo: bool, por, motivo=None):
        agora = tempo.agora_utc()
        if ativo:
            self.con.execute('UPDATE usuarios SET ativo=1, inativado_em=NULL, inativado_por=NULL, motivo_inativacao=NULL, '
                             'atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                             (agora, por, fazenda_id, usuario_id))
        else:
            self.con.execute('UPDATE usuarios SET ativo=0, inativado_em=?, inativado_por=?, motivo_inativacao=?, '
                             'atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                             (agora, por, motivo, agora, por, fazenda_id, usuario_id))


class RepositorioSessoes(Repositorio):
    def criar(self, token_hash, usuario_id, expira_em):
        self._inserir('sessoes', {'token_hash': token_hash, 'usuario_id': usuario_id, 'expira_em': expira_em})

    def obter_valida(self, token_hash):
        return self._um(
            'SELECT u.id AS usuario_id, u.fazenda_id, u.nome, u.email, u.perfil, f.nome AS fazenda_nome, '
            'f.ativo AS fazenda_ativa, fu.id AS funcionario_id FROM sessoes s JOIN usuarios u ON u.id = s.usuario_id '
            'JOIN fazendas f ON f.id = u.fazenda_id LEFT JOIN funcionarios fu ON fu.usuario_id = u.id '
            'WHERE s.token_hash=? AND s.revogada_em IS NULL AND s.expira_em > ? AND u.ativo = 1',
            token_hash, tempo.agora_utc())

    def revogar(self, token_hash, motivo):
        self.con.execute('UPDATE sessoes SET revogada_em=?, motivo_revogacao=? WHERE token_hash=? AND revogada_em IS NULL',
                         (tempo.agora_utc(), motivo, token_hash))

    def revogar_do_usuario(self, usuario_id, motivo, exceto=None):
        self.con.execute('UPDATE sessoes SET revogada_em=?, motivo_revogacao=? WHERE usuario_id=? '
                         'AND revogada_em IS NULL AND token_hash IS NOT ?',
                         (tempo.agora_utc(), motivo, usuario_id, exceto))


class RepositorioConvites(Repositorio):
    def criar(self, fazenda_id, codigo_hash, email, criado_por, expira_em, funcionario_id) -> str:
        cid = novo_id()
        self._inserir('convites', {'id': cid, 'fazenda_id': fazenda_id, 'codigo_hash': codigo_hash, 'email': email,
                                   'criado_por': criado_por, 'expira_em': expira_em, 'funcionario_id': funcionario_id})
        return cid

    def cancelar_do_funcionario(self, funcionario_id, usuario_id):
        self.con.execute('UPDATE convites SET cancelado_em=?, cancelado_por=? WHERE funcionario_id=? '
                         'AND usado_em IS NULL AND cancelado_em IS NULL', (tempo.agora_utc(), usuario_id, funcionario_id))

    def valido(self, codigo_hash, email):
        return self._um('SELECT * FROM convites WHERE codigo_hash=? AND email=? AND usado_em IS NULL '
                        'AND cancelado_em IS NULL AND expira_em > ?', codigo_hash, email, tempo.agora_utc())

    def obter(self, fazenda_id, convite_id):
        return self._um('SELECT * FROM convites WHERE fazenda_id=? AND id=?', fazenda_id, convite_id)

    def marcar_usado(self, convite_id, usuario_id):
        self.con.execute('UPDATE convites SET usado_em=?, usado_por=? WHERE id=?', (tempo.agora_utc(), usuario_id, convite_id))

    def cancelar(self, convite_id, usuario_id):
        self.con.execute('UPDATE convites SET cancelado_em=?, cancelado_por=? WHERE id=? AND usado_em IS NULL '
                         'AND cancelado_em IS NULL', (tempo.agora_utc(), usuario_id, convite_id))

    def cancelar_pendentes(self, fazenda_id, email, usuario_id):
        self.con.execute('UPDATE convites SET cancelado_em=?, cancelado_por=? WHERE fazenda_id=? AND email=? '
                         'AND usado_em IS NULL AND cancelado_em IS NULL', (tempo.agora_utc(), usuario_id, fazenda_id, email))

    def listar(self, fazenda_id):
        return self._todos(
            "SELECT c.id, c.email, c.perfil, c.funcionario_id, f.nome AS funcionario_nome, c.criado_em, c.expira_em, "
            "c.usado_em, c.cancelado_em, "
            "CASE WHEN c.usado_em IS NOT NULL THEN 'USADO' WHEN c.cancelado_em IS NOT NULL THEN 'CANCELADO' "
            "     WHEN c.expira_em <= ? THEN 'EXPIRADO' ELSE 'PENDENTE' END AS situacao "
            "FROM convites c LEFT JOIN funcionarios f ON f.id = c.funcionario_id "
            "WHERE c.fazenda_id=? ORDER BY c.criado_em DESC, c.rowid DESC", tempo.agora_utc(), fazenda_id)


class RepositorioPermissoes(Repositorio):
    """Permissões efetivas = padrão do perfil + concessões/retiradas do FUNCIONÁRIO."""

    def catalogo(self):
        return self._todos('SELECT p.codigo, p.modulo, p.descricao, p.delegavel, EXISTS (SELECT 1 FROM perfil_permissoes pp '
                           "WHERE pp.perfil = 'funcionario' AND pp.permissao = p.codigo) AS padrao "
                           'FROM permissoes p ORDER BY p.ordem')

    def padrao(self, perfil) -> set:
        return {r[0] for r in self.con.execute('SELECT permissao FROM perfil_permissoes WHERE perfil=?', (perfil,))}

    def especificas(self, funcionario_id) -> dict:
        if not funcionario_id:
            return {}
        return {r[0]: bool(r[1]) for r in self.con.execute(
            'SELECT permissao, concedida FROM funcionario_permissoes WHERE funcionario_id=?', (funcionario_id,))}

    def efetivas(self, funcionario_id, perfil) -> set:
        permissoes = self.padrao(perfil)
        if perfil == 'gerente':
            return permissoes
        for codigo, concedida in self.especificas(funcionario_id).items():
            (permissoes.add if concedida else permissoes.discard)(codigo)
        return permissoes

    def definir(self, fazenda_id, funcionario_id, permissao, concedida: bool, por) -> bool:
        """Grava a escolha; devolve True se algo mudou."""
        atual = self._valor('SELECT concedida FROM funcionario_permissoes WHERE funcionario_id=? AND permissao=?',
                            funcionario_id, permissao)
        if atual is not None and bool(atual) == bool(concedida):
            return False
        self.con.execute(
            'INSERT INTO funcionario_permissoes (fazenda_id, funcionario_id, permissao, concedida, atualizado_por) '
            'VALUES (?,?,?,?,?) ON CONFLICT (funcionario_id, permissao) DO UPDATE SET concedida=excluded.concedida, '
            'atualizado_em=?, atualizado_por=excluded.atualizado_por',
            (fazenda_id, funcionario_id, permissao, int(concedida), por, tempo.agora_utc()))
        return True


class RepositorioFuncionarios(Repositorio):
    SELECT = ('SELECT f.id, f.nome, f.funcao, f.tipo_vinculo, f.telefone, f.cpf, f.email, f.data_inicio, '
              'f.data_encerramento, f.observacoes, f.acesso_sistema, f.usuario_id, f.ativo, f.inativado_em, '
              'f.motivo_inativacao, f.fonte, f.criado_em, f.atualizado_em, u.perfil, u.ativo AS conta_ativa, '
              'u.ultimo_login_em, '
              "(SELECT CASE WHEN c.expira_em <= strftime('%Y-%m-%dT%H:%M:%SZ','now') THEN 'EXPIRADO' ELSE 'PENDENTE' END "
              ' FROM convites c WHERE c.funcionario_id = f.id AND c.usado_em IS NULL AND c.cancelado_em IS NULL '
              ' ORDER BY c.criado_em DESC LIMIT 1) AS convite_situacao '
              'FROM funcionarios f LEFT JOIN usuarios u ON u.id = f.usuario_id ')

    def obter(self, fazenda_id, funcionario_id):
        return self._um(self.SELECT + 'WHERE f.fazenda_id=? AND f.id=?', fazenda_id, funcionario_id)

    def exigir(self, fazenda_id, funcionario_id):
        f = self.obter(fazenda_id, funcionario_id)
        if f is None:
            raise ErroNaoEncontrado('Funcionário não encontrado')
        return f

    def por_usuario(self, usuario_id):
        return self._um(self.SELECT + 'WHERE f.usuario_id=?', usuario_id)

    def listar(self, fazenda_id, ativo=None):
        if ativo is None:
            return self._todos(self.SELECT + 'WHERE f.fazenda_id=? ORDER BY f.ativo DESC, f.nome', fazenda_id)
        return self._todos(self.SELECT + 'WHERE f.fazenda_id=? AND f.ativo=? ORDER BY f.nome', fazenda_id, ativo)

    def cpf_em_uso(self, fazenda_id, cpf, ignorar_id=None) -> bool:
        return self._valor('SELECT 1 FROM funcionarios WHERE fazenda_id=? AND cpf=? AND id IS NOT ?',
                           fazenda_id, cpf, ignorar_id) is not None

    def email_em_uso(self, email, ignorar_id=None) -> bool:
        """E-mail já usado por outro funcionário com acesso ou por uma conta de outra pessoa."""
        return self._valor('SELECT 1 FROM funcionarios WHERE email=? AND acesso_sistema=1 AND id IS NOT ? '
                           'UNION ALL SELECT 1 FROM usuarios u WHERE u.email=? AND NOT EXISTS '
                           '(SELECT 1 FROM funcionarios f WHERE f.usuario_id=u.id AND f.id IS ?) LIMIT 1',
                           email, ignorar_id, email, ignorar_id) is not None

    def inserir(self, fazenda_id, usuario_id, dados: dict) -> str:
        fid = novo_id()
        self._inserir('funcionarios', {'id': fid, 'fazenda_id': fazenda_id, **dados,
                                       'criado_por': usuario_id, 'atualizado_por': usuario_id})
        return fid

    def atualizar(self, fazenda_id, funcionario_id, usuario_id, campos: dict):
        _colunas_seguras(campos)
        sets = ', '.join(f'{c}=?' for c in campos)
        self.con.execute(f'UPDATE funcionarios SET {sets}, atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (*campos.values(), tempo.agora_utc(), usuario_id, fazenda_id, funcionario_id))

    def inativar(self, fazenda_id, funcionario_id, usuario_id, motivo, data_encerramento):
        agora = tempo.agora_utc()
        self.con.execute('UPDATE funcionarios SET ativo=0, acesso_sistema=0, inativado_em=?, inativado_por=?, '
                         'motivo_inativacao=?, data_encerramento=coalesce(data_encerramento, ?), atualizado_em=?, '
                         'atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (agora, usuario_id, motivo, data_encerramento, agora, usuario_id, fazenda_id, funcionario_id))

    def reativar(self, fazenda_id, funcionario_id, usuario_id):
        self.con.execute('UPDATE funcionarios SET ativo=1, inativado_em=NULL, inativado_por=NULL, motivo_inativacao=NULL, '
                         'data_encerramento=NULL, atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (tempo.agora_utc(), usuario_id, fazenda_id, funcionario_id))


# --------------------------------------------------------------------- rebanho e pastos
class RepositorioPastos(RepositorioCadastro):
    tabela = 'pastos'
    rotulo = 'Pasto'

    def ocupacao(self, pasto_id) -> int:
        return self._valor('SELECT count(*) FROM bovinos WHERE pasto_id=?', pasto_id)

    def listar_com_ocupacao(self, fazenda_id, ativo=None):
        filtro = '' if ativo is None else ' AND p.ativo=?'
        params = (fazenda_id,) if ativo is None else (fazenda_id, ativo)
        return self._todos(
            'SELECT p.*, (SELECT count(*) FROM bovinos b WHERE b.pasto_id = p.id) AS ocupacao '
            f'FROM pastos p WHERE p.fazenda_id=?{filtro} ORDER BY p.ativo DESC, p.nome', *params)


class RepositorioBovinos(Repositorio):
    SELECT = ('SELECT b.id, b.identificacao, b.marca, b.sexo, b.raca, b.data_nascimento, b.peso_kg, b.pasto_id, '
              'p.nome AS pasto_nome, b.condicao, b.situacao_alocacao, b.data_baixa, b.motivo_baixa, b.ativo, '
              'b.inativado_em, b.motivo_inativacao, b.fonte, b.criado_em, b.atualizado_em '
              'FROM bovinos b LEFT JOIN pastos p ON p.id = b.pasto_id ')

    def obter(self, fazenda_id, bovino_id):
        return self._um(self.SELECT + 'WHERE b.fazenda_id=? AND b.id=?', fazenda_id, bovino_id)

    def exigir(self, fazenda_id, bovino_id):
        b = self.obter(fazenda_id, bovino_id)
        if b is None:
            raise ErroNaoEncontrado('Bovino não encontrado')
        return b

    def por_identificacao(self, fazenda_id, identificacao):
        return self._um(self.SELECT + 'WHERE b.fazenda_id=? AND b.identificacao=? COLLATE NOCASE',
                        fazenda_id, identificacao)

    def identificacao_em_uso(self, fazenda_id, identificacao, ignorar_id=None) -> bool:
        return self._valor('SELECT 1 FROM bovinos WHERE fazenda_id=? AND identificacao=? COLLATE NOCASE AND id IS NOT ?',
                           fazenda_id, identificacao, ignorar_id) is not None

    def listar(self, fazenda_id, filtros: dict | None = None, limite=5000, deslocamento=0):
        where, params = self._filtros(fazenda_id, filtros)
        return self._todos(self.SELECT + 'WHERE ' + ' AND '.join(where) + ' ORDER BY b.identificacao LIMIT ? OFFSET ?',
                           *params, limite, deslocamento)

    def contar(self, fazenda_id, filtros: dict | None = None) -> int:
        where, params = self._filtros(fazenda_id, filtros)
        return self._valor('SELECT count(*) FROM bovinos b WHERE ' + ' AND '.join(where), *params)

    @staticmethod
    def _filtros(fazenda_id, filtros: dict | None):
        filtros = filtros or {}
        where, params = ['b.fazenda_id=?'], [fazenda_id]
        if filtros.get('sexo'):
            where.append('b.sexo=?'); params.append(filtros['sexo'])
        if filtros.get('grupo'):
            # grupos disjuntos usados pelo painel: rebanho | vendidos | mortos | inativos
            where.append({'rebanho': "b.ativo=1 AND b.condicao='VIVO'", 'vendidos': "b.ativo=1 AND b.condicao='VENDIDO'",
                          'mortos': "b.ativo=1 AND b.condicao='MORTO'", 'inativos': 'b.ativo=0'}[filtros['grupo']])
        if filtros.get('situacao_alocacao'):
            where.append('b.situacao_alocacao=?'); params.append(filtros['situacao_alocacao'])
        if filtros.get('condicao'):
            where.append('b.condicao=?'); params.append(filtros['condicao'])
        if filtros.get('ativo') is not None:
            where.append('b.ativo=?'); params.append(filtros['ativo'])
        if filtros.get('pasto_id'):
            where.append('b.pasto_id=?'); params.append(filtros['pasto_id'])
        if filtros.get('q'):
            where.append("(b.identificacao LIKE ? ESCAPE '\\' OR b.marca LIKE ? ESCAPE '\\' OR b.raca LIKE ? ESCAPE '\\')")
            termo = '%' + filtros['q'].replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
            params += [termo, termo, termo]
        return where, params

    def inserir(self, fazenda_id, usuario_id, dados: dict) -> str:
        bid = novo_id()
        self._inserir('bovinos', {'id': bid, 'fazenda_id': fazenda_id, **dados,
                                  'criado_por': usuario_id, 'atualizado_por': usuario_id})
        return bid

    def atualizar(self, fazenda_id, bovino_id, usuario_id, campos: dict):
        _colunas_seguras(campos)
        sets = ', '.join(f'{c}=?' for c in campos)
        self.con.execute(f'UPDATE bovinos SET {sets}, atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (*campos.values(), tempo.agora_utc(), usuario_id, fazenda_id, bovino_id))

    def inativar(self, fazenda_id, bovino_id, usuario_id, motivo):
        agora = tempo.agora_utc()
        self.con.execute('UPDATE bovinos SET ativo=0, inativado_em=?, inativado_por=?, motivo_inativacao=?, '
                         'atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (agora, usuario_id, motivo, agora, usuario_id, fazenda_id, bovino_id))

    def reativar(self, fazenda_id, bovino_id, usuario_id):
        self.con.execute('UPDATE bovinos SET ativo=1, inativado_em=NULL, inativado_por=NULL, motivo_inativacao=NULL, '
                         'atualizado_em=?, atualizado_por=? WHERE fazenda_id=? AND id=?',
                         (tempo.agora_utc(), usuario_id, fazenda_id, bovino_id))


class RepositorioMovimentacoes(Repositorio):
    SELECT = ('SELECT m.id, m.bovino_id, b.identificacao AS bovino_identificacao, m.tipo, m.pasto_origem_id, '
              'po.nome AS pasto_origem_nome, m.pasto_destino_id, pd.nome AS pasto_destino_nome, m.lote_id, m.motivo, '
              'm.movimentacao_estornada_id, m.data_movimentacao, m.ocorrido_em, m.registrado_por, '
              'u.email AS responsavel_email, m.fonte '
              'FROM movimentacoes m JOIN bovinos b ON b.id = m.bovino_id '
              'LEFT JOIN pastos po ON po.id = m.pasto_origem_id LEFT JOIN pastos pd ON pd.id = m.pasto_destino_id '
              'LEFT JOIN usuarios u ON u.id = m.registrado_por ')

    def inserir(self, fazenda_id, dados: dict) -> str:
        mid = novo_id()
        self._inserir('movimentacoes', {'id': mid, 'fazenda_id': fazenda_id, **dados})
        return mid

    def obter(self, fazenda_id, mov_id):
        return self._um(self.SELECT + 'WHERE m.fazenda_id=? AND m.id=?', fazenda_id, mov_id)

    def ultima_do_bovino(self, bovino_id):
        return self._valor('SELECT id FROM movimentacoes WHERE bovino_id=? ORDER BY rowid DESC LIMIT 1', bovino_id)

    def ja_estornada(self, mov_id) -> bool:
        return self._valor('SELECT 1 FROM movimentacoes WHERE movimentacao_estornada_id=?', mov_id) is not None

    def listar(self, fazenda_id, filtros: dict | None = None, limite=1000):
        filtros = filtros or {}
        where, params = ['m.fazenda_id=?'], [fazenda_id]
        for campo in ('bovino_id', 'lote_id'):
            if filtros.get(campo):
                where.append(f'm.{campo}=?'); params.append(filtros[campo])
        if filtros.get('pasto_id'):
            where.append('(m.pasto_origem_id=? OR m.pasto_destino_id=?)'); params += [filtros['pasto_id']] * 2
        return self._todos(self.SELECT + 'WHERE ' + ' AND '.join(where) + ' ORDER BY m.rowid DESC LIMIT ?',
                           *params, limite)


class RepositorioRetificacoes(Repositorio):
    def inserir(self, fazenda_id, dados: dict) -> str:
        rid = novo_id()
        self._inserir('retificacoes', {'id': rid, 'fazenda_id': fazenda_id, 'entidade': 'bovinos', **dados})
        return rid

    def listar(self, fazenda_id, bovino_id):
        return self._todos('SELECT * FROM retificacoes WHERE fazenda_id=? AND registro_id=? ORDER BY criado_em',
                           fazenda_id, bovino_id)


# --------------------------------------------------------------------- sanidade
class RepositorioTiposVacina(RepositorioCadastro):
    tabela = 'tipos_vacina'
    rotulo = 'Tipo de vacina'

    def por_nome_ativo(self, fazenda_id, nome):
        return self._um('SELECT * FROM tipos_vacina WHERE fazenda_id=? AND ativo=1 AND nome=? COLLATE NOCASE',
                        fazenda_id, nome)


class RepositorioMedicamentos(RepositorioCadastro):
    tabela = 'medicamentos'
    rotulo = 'Medicamento'


class RepositorioVacinacoes(Repositorio):
    SELECT = ('SELECT v.id, v.bovino_id, b.identificacao AS bovino_identificacao, v.tipo_vacina_id, '
              't.nome AS vacina_nome, v.status, v.numero_dose, v.data_prevista, v.data_aplicacao, v.dose, '
              'v.lote_produto, v.observacoes, v.motivo_cancelamento, v.cancelado_em, v.retifica_vacinacao_id, '
              'CASE WHEN v.status = \'APLICADA\' AND t.intervalo_reforco_dias IS NOT NULL '
              "     THEN date(v.data_aplicacao, '+' || t.intervalo_reforco_dias || ' days') END AS proxima_dose_em, "
              'v.fonte, v.criado_em, v.atualizado_em '
              'FROM vacinacoes v JOIN bovinos b ON b.id = v.bovino_id JOIN tipos_vacina t ON t.id = v.tipo_vacina_id ')

    def obter(self, fazenda_id, vac_id):
        return self._um(self.SELECT + 'WHERE v.fazenda_id=? AND v.id=?', fazenda_id, vac_id)

    def exigir(self, fazenda_id, vac_id):
        v = self.obter(fazenda_id, vac_id)
        if v is None:
            raise ErroNaoEncontrado('Vacinação não encontrada')
        return v

    def pendente(self, bovino_id, tipo_id):
        return self._um("SELECT * FROM vacinacoes WHERE bovino_id=? AND tipo_vacina_id=? AND status='PENDENTE'",
                        bovino_id, tipo_id)

    def datas_aplicadas(self, bovino_id, tipo_id) -> list[str]:
        return [r[0] for r in self.con.execute(
            "SELECT data_aplicacao FROM vacinacoes WHERE bovino_id=? AND tipo_vacina_id=? AND status='APLICADA' "
            'AND data_aplicacao IS NOT NULL ORDER BY data_aplicacao', (bovino_id, tipo_id))]

    def pendentes_do_bovino(self, bovino_id) -> list[str]:
        return [r[0] for r in self.con.execute("SELECT id FROM vacinacoes WHERE bovino_id=? AND status='PENDENTE'",
                                               (bovino_id,))]

    def inserir(self, fazenda_id, dados: dict) -> str:
        vid = novo_id()
        self._inserir('vacinacoes', {'id': vid, 'fazenda_id': fazenda_id, **dados})
        return vid

    def atualizar(self, vac_id, usuario_id, campos: dict):
        _colunas_seguras(campos)
        sets = ', '.join(f'{c}=?' for c in campos)
        self.con.execute(f'UPDATE vacinacoes SET {sets}, atualizado_em=?, atualizado_por=? WHERE id=?',
                         (*campos.values(), tempo.agora_utc(), usuario_id, vac_id))

    def listar(self, fazenda_id, filtros: dict | None = None, limite=5000):
        filtros = filtros or {}
        where, params = ['v.fazenda_id=?'], [fazenda_id]
        for campo in ('status', 'bovino_id', 'tipo_vacina_id'):
            if filtros.get(campo):
                where.append(f'v.{campo}=?'); params.append(filtros[campo])
        return self._todos(self.SELECT + 'WHERE ' + ' AND '.join(where) +
                           ' ORDER BY coalesce(v.data_aplicacao, v.data_prevista) DESC, v.rowid DESC LIMIT ?',
                           *params, limite)


class RepositorioManejos(Repositorio):
    SELECT = ('SELECT m.id, m.bovino_id, b.identificacao AS bovino_identificacao, m.categoria, m.descricao, '
              'm.data_manejo, m.medicamento_id, md.nome AS medicamento_nome, m.dose, m.unidade_dose, m.via_aplicacao, '
              'm.status, m.anulado_em, m.motivo_anulacao, m.responsavel_email, m.fonte, m.criado_em '
              'FROM manejos m JOIN bovinos b ON b.id = m.bovino_id LEFT JOIN medicamentos md ON md.id = m.medicamento_id ')

    def obter(self, fazenda_id, manejo_id):
        return self._um(self.SELECT + 'WHERE m.fazenda_id=? AND m.id=?', fazenda_id, manejo_id)

    def inserir(self, fazenda_id, dados: dict) -> str:
        mid = novo_id()
        self._inserir('manejos', {'id': mid, 'fazenda_id': fazenda_id, **dados})
        return mid

    def anular(self, manejo_id, usuario_id, motivo):
        self.con.execute("UPDATE manejos SET status='ANULADO', anulado_em=?, anulado_por=?, motivo_anulacao=? WHERE id=?",
                         (tempo.agora_utc(), usuario_id, motivo, manejo_id))

    def listar(self, fazenda_id, filtros: dict | None = None, limite=5000):
        filtros = filtros or {}
        where, params = ['m.fazenda_id=?'], [fazenda_id]
        for campo in ('bovino_id', 'status'):
            if filtros.get(campo):
                where.append(f'm.{campo}=?'); params.append(filtros[campo])
        return self._todos(self.SELECT + 'WHERE ' + ' AND '.join(where) + ' ORDER BY m.data_manejo DESC, m.rowid DESC '
                           'LIMIT ?', *params, limite)


class RepositorioAtividades(Repositorio):
    SELECT = ('SELECT a.id, a.descricao, a.responsavel_id, '
              'coalesce(u.email, fr.email, a.responsavel_email) AS responsavel_email, '
              'coalesce(fr.nome, a.responsavel_email) AS responsavel_nome, fr.usuario_id AS responsavel_usuario_id, '
              'a.prazo, a.bovino_id, b.identificacao AS bovino_identificacao, a.pasto_id, '
              'p.nome AS pasto_nome, a.status, a.executado_por, fe.nome AS executado_por_nome, a.data_execucao, '
              'a.observacao_execucao, a.concluida_em, a.concluida_por, uc.nome AS concluida_por_nome, '
              'a.cancelada_em, a.motivo_cancelamento, a.criado_em, a.criado_por, ucr.nome AS criado_por_nome, a.fonte '
              'FROM atividades a LEFT JOIN funcionarios fr ON fr.id = a.responsavel_id '
              'LEFT JOIN usuarios u ON u.id = fr.usuario_id '
              'LEFT JOIN funcionarios fe ON fe.id = a.executado_por '
              'LEFT JOIN usuarios uc ON uc.id = a.concluida_por LEFT JOIN usuarios ucr ON ucr.id = a.criado_por '
              'LEFT JOIN bovinos b ON b.id = a.bovino_id LEFT JOIN pastos p ON p.id = a.pasto_id ')

    def obter(self, fazenda_id, atividade_id):
        return self._um(self.SELECT + 'WHERE a.fazenda_id=? AND a.id=?', fazenda_id, atividade_id)

    def inserir(self, fazenda_id, dados: dict) -> str:
        aid = novo_id()
        self._inserir('atividades', {'id': aid, 'fazenda_id': fazenda_id, **dados})
        return aid

    def atualizar(self, atividade_id, usuario_id, campos: dict):
        _colunas_seguras(campos)
        sets = ', '.join(f'{c}=?' for c in campos)
        self.con.execute(f'UPDATE atividades SET {sets}, atualizado_em=?, atualizado_por=? WHERE id=?',
                         (*campos.values(), tempo.agora_utc(), usuario_id, atividade_id))

    def listar(self, fazenda_id, responsavel_id=None, limite=5000, status=None):
        where, params = ['a.fazenda_id=?'], [fazenda_id]
        if responsavel_id:
            where.append('(a.responsavel_id=? OR a.executado_por=?)'); params += [responsavel_id, responsavel_id]
        if status:
            where.append('a.status=?'); params.append(status)
        return self._todos(self.SELECT + 'WHERE ' + ' AND '.join(where) + ' ORDER BY a.rowid DESC LIMIT ?',
                           *params, limite)


# --------------------------------------------------------------------- consultas
class RepositorioHistorico(Repositorio):
    def listar(self, fazenda_id, bovino_id=None, limite=1000):
        filtro, params = ('', ()) if not bovino_id else (' AND h.bovino_id=?', (bovino_id,))
        return self._todos(
            'SELECT h.id, h.bovino_id, coalesce(b.identificacao, h.referencia_legada) AS bovino_identificacao, '
            'h.tipo_evento, h.descricao, h.entidade, h.registro_id, h.responsavel_email, h.ocorrido_em, h.fonte '
            'FROM historico h LEFT JOIN bovinos b ON b.id = h.bovino_id '
            f'WHERE h.fazenda_id=?{filtro} ORDER BY h.ocorrido_em DESC, h.rowid DESC LIMIT ?',
            fazenda_id, *params, limite)


class RepositorioAuditoria(Repositorio):
    def registrar(self, acao, entidade, registro_id, fazenda_id=None, usuario_id=None, ip=None, dados=None):
        self._inserir('auditoria', {'fazenda_id': fazenda_id, 'usuario_id': usuario_id, 'entidade': entidade,
                                    'registro_id': registro_id, 'acao': acao, 'ip': ip,
                                    'dados_novos': json.dumps(dados, ensure_ascii=False) if dados is not None else None})

    def falhas_login(self, desde, email=None, ip=None) -> int:
        if email is not None:
            return self._valor("SELECT count(*) FROM auditoria WHERE acao='LOGIN_FALHOU' AND registro_id=? "
                               'AND ocorrido_em > ?', email, desde)
        return self._valor("SELECT count(*) FROM auditoria WHERE acao='LOGIN_FALHOU' AND ip=? AND ocorrido_em > ?",
                           ip, desde)

    def listar(self, fazenda_id, filtros: dict | None = None, limite=1000):
        filtros = filtros or {}
        where, params = ['a.fazenda_id=?'], [fazenda_id]
        for campo in ('entidade', 'registro_id', 'acao', 'usuario_id'):
            if filtros.get(campo):
                where.append(f'a.{campo}=?'); params.append(filtros[campo])
        return self._todos('SELECT a.id, a.entidade, a.registro_id, a.acao, a.usuario_id, u.email AS usuario_email, '
                           'a.dados_anteriores, a.dados_novos, a.ip, a.ocorrido_em FROM auditoria a '
                           'LEFT JOIN usuarios u ON u.id = a.usuario_id WHERE ' + ' AND '.join(where) +
                           ' ORDER BY a.id DESC LIMIT ?', *params, limite)
