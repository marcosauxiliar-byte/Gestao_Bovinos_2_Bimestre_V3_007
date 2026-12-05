"""Migração do banco da V3 (registros JSON genéricos) para o modelo relacional V4.

Garantias de segurança
  * O banco de origem é aberto SOMENTE LEITURA (URI mode=ro) e copiado para a
    memória antes de qualquer leitura; ele nunca é alterado.
  * O banco V4 é gerado em um arquivo temporário e só recebe o nome final se
    todas as validações passarem. Em caso de falha, nada é deixado no destino.
  * O destino nunca é sobrescrito: se já existir, a migração é recusada.
  * Nenhum registro é descartado em silêncio: cada linha da V3 é copiada para
    legado_registros_v3 (com o destino que recebeu) e toda correção ou
    pendência é registrada em migracao_inconsistencias e no relatório.

Uso
  python backend/v4/migrar_v3_para_v4.py --origem dados.sqlite3 \
         --destino migracao_saida/dados_v4.sqlite3

  Gera também <destino>.relatorio_migracao.json e .md.
  A troca do banco em produção NÃO é feita por este script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

VERSAO_SCRIPT = '4.0.3-etapa3'
# Consultas que todo funcionário da V3 já tinha; preservadas como permissões explícitas na V4.
CONSULTAS_V3 = ('painel.consultar', 'bovinos.consultar', 'pastos.consultar', 'vacinas.consultar',
                'vacinacoes.consultar', 'manejos.consultar', 'medicamentos.consultar', 'historico.consultar')
AQUI = Path(__file__).resolve().parent
SCHEMA_TABELAS = AQUI / 'schema_tabelas.sql'
SCHEMA_REGRAS = AQUI / 'schema_regras.sql'

KINDS_CONHECIDOS = {'config', 'pastos', 'vacinas', 'bovinos', 'vacinacoes', 'manejo', 'tarefas', 'historico'}
CAMPOS_BOVINO_V3 = {'id', 'marca', 'sexo', 'raca', 'peso', 'nascimento', 'pasto', 'situacao'}
CATEGORIAS_MANEJO = {'Cuidados diários', 'Lactação', 'Reprodução', 'Medicamento', 'Vermífugo', 'Outro'}


class ErroMigracao(Exception):
    """Falha que aborta a migração sem gerar o destino."""


# ----------------------------------------------------------------------------
# Utilitários
# ----------------------------------------------------------------------------
def agora_iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def novo_id() -> str:
    return uuid.uuid4().hex


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, 'rb') as f:
        for bloco in iter(lambda: f.read(1 << 20), b''):
            h.update(bloco)
    return h.hexdigest()


def texto(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def data_valida(v) -> str | None:
    s = texto(v)
    if not s:
        return None
    try:
        return date.fromisoformat(s).isoformat() if len(s) == 10 else None
    except ValueError:
        return None


def chave_nome(v) -> str:
    """Comparação de nomes: sem espaços extras e sem diferença de maiúsculas."""
    return ' '.join(str(v or '').split()).casefold()


def epoch_para_iso(v) -> str:
    try:
        return datetime.fromtimestamp(int(v), timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except (TypeError, ValueError, OverflowError, OSError):
        return '1970-01-01T00:00:00Z'


# ----------------------------------------------------------------------------
# Migrador
# ----------------------------------------------------------------------------
class Migrador:
    def __init__(self, origem: Path, destino: Path):
        self.origem = origem
        self.destino = destino
        self.tmp = destino.with_name(destino.name + '.em_andamento')
        self.agora = agora_iso()
        self.execucao_id = novo_id()
        self.inconsistencias: list[dict] = []
        self.legado: list[tuple] = []
        self.ids_usados: dict[str, set] = defaultdict(set)
        self.contagem_origem: Counter = Counter()
        # mapas (fazenda, chave_v3) -> id V4
        self.usuario_por_email: dict[str, str] = {}
        self.usuario_fazenda: dict[str, str] = {}
        self.pasto_por_nome: dict[tuple, str] = {}
        self.vacina_por_nome: dict[tuple, str] = {}
        self.bovino_por_ref: dict[tuple, str] = {}

    # ---------------------------------------------------------------- relato
    def relatar(self, severidade, codigo, descricao, acao, fazenda=None, kind=None, registro=None):
        self.inconsistencias.append(dict(severidade=severidade, codigo=codigo, fazenda_id=fazenda, kind=kind,
                                         registro_origem=registro, descricao=descricao, acao_tomada=acao))

    def guardar_legado(self, tabela, chave, fazenda, kind, dados, destino_tabela, destino_id, situacao):
        self.legado.append((tabela, chave, fazenda, kind, json.dumps(dados, ensure_ascii=False, sort_keys=True),
                            destino_tabela, destino_id, situacao))

    def id_preservado(self, tabela, original) -> str:
        """Mantém o id da V3 quando possível; gera outro se houver colisão."""
        o = texto(original)
        if o and len(o) <= 64 and o not in self.ids_usados[tabela]:
            self.ids_usados[tabela].add(o)
            return o
        n = novo_id()
        self.ids_usados[tabela].add(n)
        if o:
            self.relatar('INFO', 'ID_REGERADO', f'Id "{o}" já usado ou inválido em {tabela}; gerado {n}.',
                         'Novo id gerado; id original preservado no legado.', kind=tabela, registro=o)
        return n

    # --------------------------------------------------------------- leitura
    def ler_origem(self) -> sqlite3.Connection:
        if not self.origem.is_file():
            raise ErroMigracao(f'Banco de origem não encontrado: {self.origem}')
        uri = 'file:' + self.origem.resolve().as_posix() + '?mode=ro'
        fonte = sqlite3.connect(uri, uri=True)
        mem = sqlite3.connect(':memory:')
        fonte.backup(mem)          # cópia consistente, mesmo com o servidor V3 ligado
        fonte.close()
        mem.row_factory = sqlite3.Row
        try:
            tabelas = {r[0] for r in mem.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            faltando = {'users', 'sessions', 'invites', 'records'} - tabelas
            if faltando:
                raise ErroMigracao(f'O arquivo não parece ser um banco da V3 (faltam tabelas: {sorted(faltando)})')
            if 'fazendas' in tabelas or 'schema_versao' in tabelas:
                raise ErroMigracao('O arquivo de origem já contém tabelas da V4; migração recusada')
            ok = mem.execute('PRAGMA integrity_check').fetchone()[0]
            if ok != 'ok':
                raise ErroMigracao(f'Banco de origem corrompido (integrity_check: {ok})')
        except BaseException:
            mem.close()
            raise
        return mem

    # ------------------------------------------------------------- execução
    def executar(self) -> dict:
        if self.destino.exists():
            raise ErroMigracao(f'Destino já existe e não será sobrescrito: {self.destino}')
        if self.tmp.exists():
            self.tmp.unlink()
        self.destino.parent.mkdir(parents=True, exist_ok=True)
        origem_sha = sha256_arquivo(self.origem)
        origem_bytes = self.origem.stat().st_size
        v3 = self.ler_origem()
        db = sqlite3.connect(self.tmp)
        try:
            db.execute('PRAGMA foreign_keys = ON')
            db.executescript(SCHEMA_TABELAS.read_text(encoding='utf-8'))
            db.execute('BEGIN')
            db.execute('INSERT INTO migracao_execucoes VALUES (?,?,?,?,?,?,?,?)',
                       (self.execucao_id, self.agora, None, str(self.origem.resolve()), origem_sha,
                        origem_bytes, VERSAO_SCRIPT, None))
            records = self.carregar_records(v3)
            self.migrar_fazendas(db, v3, records)
            self.migrar_usuarios(db, v3)
            self.migrar_sessoes(db, v3)
            self.migrar_convites(db, v3)
            self.migrar_pastos(db, records)
            self.migrar_tipos_vacina(db, records)
            self.migrar_bovinos(db, records)
            self.migrar_vacinacoes(db, records)
            self.migrar_manejos(db, records)
            self.migrar_atividades(db, records)
            self.migrar_historico(db, records)
            self.migrar_kinds_desconhecidos(records)
            self.verificar_capacidade(db)
            self.gravar_rastreabilidade(db)
            db.execute('COMMIT')
            # Regras (triggers) só depois da carga; validam todo dado novo dali em diante.
            db.executescript(SCHEMA_REGRAS.read_text(encoding='utf-8'))
            validacao = self.validar(db, v3)
            resultado = 'SUCESSO_COM_ALERTAS' if self.inconsistencias else 'SUCESSO'
            db.execute('UPDATE migracao_execucoes SET concluida_em=?, resultado=? WHERE id=?',
                       (agora_iso(), resultado, self.execucao_id))
            db.commit()
            relatorio = self.montar_relatorio(db, origem_sha, origem_bytes, validacao, resultado)
        except BaseException:
            db.close()
            v3.close()
            if self.tmp.exists():
                self.tmp.unlink()      # rollback: nada fica no destino
            raise
        db.close()
        v3.close()
        os.replace(self.tmp, self.destino)
        self.escrever_relatorio(relatorio)
        return relatorio

    # ----------------------------------------------------------- carregamento
    def carregar_records(self, v3) -> dict:
        por_kind: dict[str, list] = defaultdict(list)
        for r in v3.execute('SELECT rowid, farm, kind, id, data FROM records ORDER BY rowid'):
            self.contagem_origem['records:' + str(r['kind'])] += 1
            chave = f"{r['farm']}|{r['kind']}|{r['id']}"
            try:
                dados = json.loads(r['data'])
                if not isinstance(dados, dict):
                    raise ValueError('JSON não é objeto')
            except (ValueError, TypeError) as e:
                self.relatar('ERRO', 'JSON_INVALIDO', f'Registro com JSON ilegível: {e}',
                             'Preservado apenas no legado (texto bruto).', r['farm'], r['kind'], chave)
                self.guardar_legado('records', chave, r['farm'], r['kind'], {'_bruto': r['data']},
                                    None, None, 'PRESERVADO_SOMENTE_LEGADO')
                continue
            por_kind[r['kind']].append({'farm': r['farm'], 'id': r['id'], 'chave': chave, 'd': dados})
        return por_kind

    # --------------------------------------------------------------- fazendas
    def migrar_fazendas(self, db, v3, records):
        nomes = {x['farm']: texto(x['d'].get('nome')) for x in records.get('config', []) if x['id'] == 'farm'}
        farms = set(nomes)
        farms |= {r[0] for r in v3.execute('SELECT DISTINCT farm FROM users')}
        farms |= {r[0] for r in v3.execute('SELECT DISTINCT farm FROM invites')}
        farms |= {x['farm'] for lista in records.values() for x in lista}
        for farm in sorted(f for f in farms if f is not None):
            nome = nomes.get(farm)
            if not nome:
                nome = f'Fazenda sem nome ({farm[:8]})'
                self.relatar('ALERTA', 'FAZENDA_SEM_NOME', 'Fazenda sem registro de configuração/nome na V3.',
                             f'Criada com o nome provisório "{nome}".', farm)
            self.ids_usados['fazendas'].add(farm)
            db.execute('INSERT INTO fazendas (id, nome, fonte, criado_em, atualizado_em) VALUES (?,?,?,?,?)',
                       (farm, nome, 'MIGRACAO_V3', self.agora, self.agora))
        for x in records.get('config', []):
            self.guardar_legado('records', x['chave'], x['farm'], 'config', x['d'], 'fazendas', x['farm'],
                                'MIGRADO' if x['id'] == 'farm' else 'PRESERVADO_SOMENTE_LEGADO')
            if x['id'] != 'farm':
                self.relatar('ALERTA', 'CONFIG_DESCONHECIDA', f'Configuração "{x["id"]}" sem equivalente na V4.',
                             'Preservada apenas no legado.', x['farm'], 'config', x['chave'])

    # --------------------------------------------------------------- usuários
    def migrar_usuarios(self, db, v3):
        for u in v3.execute('SELECT rowid, * FROM users ORDER BY rowid'):
            self.contagem_origem['users'] += 1
            email = str(u['email'] or '').strip().lower()
            legado = {k: u[k] for k in ('email', 'nome', 'farm', 'role')}
            legado['pw'] = '[hash preservado em usuarios.senha_hash]'
            if not email or '@' not in email or email in self.usuario_por_email:
                self.relatar('ERRO', 'USUARIO_EMAIL_INVALIDO_OU_DUPLICADO', f'Usuário com email "{u["email"]}".',
                             'Não migrado; preservado no legado para análise manual.', u['farm'], 'users', u['email'])
                self.guardar_legado('users', str(u['email']), u['farm'], None, legado, None, None,
                                    'PRESERVADO_SOMENTE_LEGADO')
                continue
            if not u['pw'] or ':' not in u['pw']:
                self.relatar('ERRO', 'USUARIO_SEM_SENHA', f'Usuário {email} sem hash de senha válido.',
                             'Não migrado; preservado no legado.', u['farm'], 'users', email)
                self.guardar_legado('users', str(u['email']), u['farm'], None, legado, None, None,
                                    'PRESERVADO_SOMENTE_LEGADO')
                continue
            perfil = u['role'] if u['role'] in ('gerente', 'funcionario') else 'funcionario'
            situacao = 'MIGRADO'
            if perfil != u['role']:
                situacao = 'MIGRADO_COM_AJUSTE'
                self.relatar('ALERTA', 'PERFIL_DESCONHECIDO', f'Perfil "{u["role"]}" de {email}.',
                             'Migrado como funcionário.', u['farm'], 'users', email)
            nome = texto(u['nome']) or email.split('@')[0]
            uid = novo_id()
            db.execute('INSERT INTO usuarios (id, fazenda_id, email, nome, senha_hash, perfil, fonte, criado_em, '
                       'atualizado_em) VALUES (?,?,?,?,?,?,?,?,?)',
                       (uid, u['farm'], email, nome, u['pw'], perfil, 'MIGRACAO_V3', self.agora, self.agora))
            # Etapa 3: todo usuário da V3 vira também um cadastro de FUNCIONÁRIO com acesso ao sistema.
            # O funcionário recebe o MESMO id do usuário, o que mantém os vínculos das tarefas da V3.
            db.execute('INSERT INTO funcionarios (id, fazenda_id, nome, funcao, tipo_vinculo, email, data_inicio, '
                       'acesso_sistema, usuario_id, fonte, criado_em, atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                       (uid, u['farm'], nome, 'Gerente' if perfil == 'gerente' else 'Funcionário',
                        'Proprietário' if perfil == 'gerente' else 'Outro', email, self.agora[:10], 1, uid,
                        'MIGRACAO_V3', self.agora, self.agora))
            if perfil != 'gerente':
                # Na V3 todo funcionário consultava os módulos do rebanho. Como na V4 nenhuma consulta é
                # automática, a migração preserva esse acesso como concessão explícita (revogável pelo gerente).
                for codigo in CONSULTAS_V3:
                    db.execute('INSERT INTO funcionario_permissoes (fazenda_id, funcionario_id, permissao, concedida, '
                               'atualizado_em, atualizado_por) VALUES (?,?,?,1,?,?)',
                               (u['farm'], uid, codigo, self.agora, uid))
            self.usuario_por_email[email] = uid
            self.usuario_fazenda[uid] = u['farm']
            self.guardar_legado('users', str(u['email']), u['farm'], None, legado, 'usuarios', uid, situacao)
        if self.usuario_por_email:
            self.relatar('INFO', 'FUNCIONARIO_DATA_INICIO', 'A V3 não guarda função, vínculo nem data de início.',
                         'Cadastro de funcionário criado com a data da migração; o gerente pode completar os dados.',
                         kind='users')
        for (fid,) in db.execute("SELECT id FROM fazendas f WHERE NOT EXISTS (SELECT 1 FROM usuarios u "
                                 "WHERE u.fazenda_id=f.id AND u.perfil='gerente')").fetchall():
            self.relatar('ALERTA', 'FAZENDA_SEM_GERENTE', 'Fazenda sem nenhum gerente.',
                         'Nenhuma ação automática; definir gerente manualmente.', fid)

    def usuario_da_fazenda(self, email, farm):
        uid = self.usuario_por_email.get(str(email or '').strip().lower())
        return uid if uid and self.usuario_fazenda.get(uid) == farm else None

    # --------------------------------------------------------------- sessões
    def migrar_sessoes(self, db, v3):
        for s in v3.execute('SELECT * FROM sessions'):
            self.contagem_origem['sessions'] += 1
            uid = self.usuario_por_email.get(str(s['email'] or '').lower())
            chave = str(s['token'])
            if not uid or len(chave) != 64:
                self.guardar_legado('sessions', chave, None, None, {'email': s['email'], 'expires': s['expires']},
                                    None, None, 'PRESERVADO_SOMENTE_LEGADO')
                self.relatar('INFO', 'SESSAO_ORFA', 'Sessão de usuário inexistente ou token fora do padrão.',
                             'Não migrada (dado técnico); preservada no legado.', kind='sessions')
                continue
            db.execute('INSERT INTO sessoes (token_hash, usuario_id, criada_em, expira_em) VALUES (?,?,?,?)',
                       (chave, uid, self.agora, epoch_para_iso(s['expires'])))
            self.guardar_legado('sessions', chave, None, None, {'email': s['email'], 'expires': s['expires']},
                                'sessoes', chave, 'MIGRADO')

    # --------------------------------------------------------------- convites
    def migrar_convites(self, db, v3):
        for i in v3.execute('SELECT * FROM invites'):
            self.contagem_origem['invites'] += 1
            chave = str(i['code'])
            dados = {'email': i['email'], 'farm': i['farm'], 'expires': i['expires']}
            email = str(i['email'] or '').strip().lower()
            if len(chave) != 64 or '@' not in email:
                self.guardar_legado('invites', chave, i['farm'], None, dados, None, None, 'PRESERVADO_SOMENTE_LEGADO')
                self.relatar('ALERTA', 'CONVITE_INVALIDO', 'Convite com código ou email fora do padrão.',
                             'Preservado apenas no legado.', i['farm'], 'invites')
                continue
            cid = novo_id()
            db.execute('INSERT INTO convites (id, fazenda_id, codigo_hash, email, criado_em, expira_em, fonte) '
                       'VALUES (?,?,?,?,?,?,?)', (cid, i['farm'], chave, email, self.agora,
                                                  epoch_para_iso(i['expires']), 'MIGRACAO_V3'))
            self.guardar_legado('invites', chave, i['farm'], None, dados, 'convites', cid, 'MIGRADO')

    # ----------------------------------------------------------------- pastos
    def migrar_pastos(self, db, records):
        for x in records.get('pastos', []):
            d, farm = x['d'], x['farm']
            nome = texto(d.get('nome'))
            situacao = 'MIGRADO'
            if not nome:
                nome = f'Pasto sem nome ({x["id"]})'
                situacao = 'MIGRADO_COM_AJUSTE'
                self.relatar('ERRO', 'PASTO_SEM_NOME', 'Pasto sem nome.', f'Migrado como "{nome}".', farm, 'pastos', x['chave'])
            try:
                capacidade = int(d.get('capacidade'))
            except (TypeError, ValueError):
                capacidade = 0
            if capacidade <= 0:
                ocup = sum(1 for b in records.get('bovinos', []) if b['farm'] == farm
                           and chave_nome(b['d'].get('pasto')) == chave_nome(nome) and b['d'].get('situacao') == 'Ativo')
                novo = max(1, ocup)
                self.relatar('ERRO', 'PASTO_CAPACIDADE_INVALIDA',
                             f'Pasto "{nome}" com capacidade "{d.get("capacidade")}".',
                             f'Capacidade provisória {novo} (ocupação atual); revisar.', farm, 'pastos', x['chave'])
                capacidade, situacao = novo, 'MIGRADO_COM_AJUSTE'
            tipo = texto(d.get('tipo'))
            if tipo not in (None, 'Próprio', 'Alugado'):
                self.relatar('ALERTA', 'PASTO_TIPO_DESCONHECIDO', f'Tipo "{tipo}" no pasto "{nome}".',
                             'Tipo deixado em branco; valor original nas observações.', farm, 'pastos', x['chave'])
                obs, tipo, situacao = f'Tipo na V3: {tipo}', None, 'MIGRADO_COM_AJUSTE'
            else:
                obs = None
            pid = self.id_preservado('pastos', x['id'])
            chave = (farm, chave_nome(nome))
            ativo, inativado_em, motivo = 1, None, None
            if chave in self.pasto_por_nome:
                ativo, inativado_em = 0, self.agora
                motivo = f'Duplicado na V3 do pasto {self.pasto_por_nome[chave]}; inativado na migração'
                situacao = 'MIGRADO_INATIVO'
                self.relatar('ALERTA', 'PASTO_DUPLICADO', f'Pasto "{nome}" duplicado (sem diferenciar maiúsculas).',
                             f'Migrado inativo; animais apontam para {self.pasto_por_nome[chave]}.', farm, 'pastos', x['chave'])
            else:
                self.pasto_por_nome[chave] = pid
            db.execute('INSERT INTO pastos (id, fazenda_id, nome, tipo, capacidade, observacoes, ativo, inativado_em, '
                       'motivo_inativacao, fonte, criado_em, atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                       (pid, farm, nome, tipo, capacidade, obs, ativo, inativado_em, motivo, 'MIGRACAO_V3',
                        self.agora, self.agora))
            self.guardar_legado('records', x['chave'], farm, 'pastos', d, 'pastos', pid, situacao)

    # ---------------------------------------------------------- tipos vacina
    def criar_tipo_vacina(self, db, farm, nome, vid, ativo=1, motivo=None, sexo=None, idade=None, obs=None):
        db.execute('INSERT INTO tipos_vacina (id, fazenda_id, nome, sexo_indicado, idade_indicada, observacoes, ativo, '
                   'inativado_em, motivo_inativacao, fonte, criado_em, atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                   (vid, farm, nome, sexo, idade, obs, ativo, None if ativo else self.agora, motivo, 'MIGRACAO_V3',
                    self.agora, self.agora))

    def migrar_tipos_vacina(self, db, records):
        mapa_sexo = {'fêmea': 'Fêmea', 'femea': 'Fêmea', 'f': 'Fêmea', 'fêmeas': 'Fêmea', 'femeas': 'Fêmea',
                     'macho': 'Macho', 'm': 'Macho', 'machos': 'Macho',
                     'ambos': 'Ambos', 'todos': 'Ambos', 'ambos os sexos': 'Ambos'}
        for x in records.get('vacinas', []):
            d, farm = x['d'], x['farm']
            nome = texto(d.get('nome')) or f'Vacina sem nome ({x["id"]})'
            situacao, obs = 'MIGRADO', None
            sexo_txt = texto(d.get('sexo'))
            sexo = mapa_sexo.get(chave_nome(sexo_txt)) if sexo_txt else None
            if sexo_txt and not sexo:
                obs, situacao = f'Sexo indicado na V3: {sexo_txt}', 'MIGRADO_COM_AJUSTE'
                self.relatar('ALERTA', 'VACINA_SEXO_TEXTO_LIVRE', f'Sexo indicado "{sexo_txt}" na vacina "{nome}".',
                             'Campo estruturado em branco; texto original nas observações.', farm, 'vacinas', x['chave'])
            vid = self.id_preservado('tipos_vacina', x['id'])
            chave = (farm, chave_nome(nome))
            if chave in self.vacina_por_nome:
                motivo = f'Duplicado na V3 do tipo {self.vacina_por_nome[chave]}; inativado na migração'
                self.criar_tipo_vacina(db, farm, nome, vid, 0, motivo, sexo, texto(d.get('idade')), obs)
                self.relatar('ALERTA', 'VACINA_DUPLICADA', f'Tipo de vacina "{nome}" cadastrado mais de uma vez.',
                             f'Migrado inativo; vacinações vinculadas a {self.vacina_por_nome[chave]}.', farm, 'vacinas', x['chave'])
                situacao = 'MIGRADO_INATIVO'
            else:
                self.vacina_por_nome[chave] = vid
                self.criar_tipo_vacina(db, farm, nome, vid, 1, None, sexo, texto(d.get('idade')), obs)
            self.guardar_legado('records', x['chave'], farm, 'vacinas', d, 'tipos_vacina', vid, situacao)

    def resolver_vacina(self, db, farm, nome, chave_registro):
        nome_txt = texto(nome) or '(vacina não informada)'
        chave = (farm, chave_nome(nome_txt))
        if chave not in self.vacina_por_nome:
            vid = novo_id()
            self.criar_tipo_vacina(db, farm, nome_txt, vid, 0,
                                   'Referenciado por vacinação da V3 sem cadastro correspondente (criado na migração)')
            self.vacina_por_nome[chave] = vid
            self.relatar('ERRO', 'VACINA_INEXISTENTE', f'Vacinação cita a vacina "{nome_txt}", que não está cadastrada.',
                         f'Criado tipo de vacina INATIVO {vid} para preservar o vínculo.', farm, 'vacinacoes', chave_registro)
        return self.vacina_por_nome[chave]

    # ---------------------------------------------------------------- bovinos
    def migrar_bovinos(self, db, records):
        mapa_sexo = {'fêmea': 'Fêmea', 'femea': 'Fêmea', 'f': 'Fêmea', 'macho': 'Macho', 'm': 'Macho'}
        mapa_cond = {'Ativo': 'VIVO', 'Vendido': 'VENDIDO', 'Morto': 'MORTO', 'Falecido': 'MORTO'}
        identificacoes: dict[tuple, int] = Counter()
        for x in records.get('bovinos', []):
            d, farm, chave_reg = x['d'], x['farm'], x['chave']
            ajustes: list[str] = []
            ref = str(x['id'])
            ident = texto(ref) or f'SEM-ID-{novo_id()[:6]}'
            k = (farm, ident.casefold())
            identificacoes[k] += 1
            if identificacoes[k] > 1:
                novo = f'{ident} #dup{identificacoes[k]}'
                self.relatar('ERRO', 'BOVINO_IDENTIFICACAO_DUPLICADA',
                             f'Identificação "{ident}" repetida (diferença só de maiúsculas/espaços).',
                             f'Migrado como "{novo}"; corrigir por retificação.', farm, 'bovinos', chave_reg)
                ident = novo
                ajustes.append('identificação')
            sexo_txt = texto(d.get('sexo'))
            sexo = sexo_txt if sexo_txt in ('Fêmea', 'Macho') else mapa_sexo.get(chave_nome(sexo_txt))
            if sexo_txt and not sexo:
                ajustes.append('sexo')
                self.relatar('ALERTA', 'BOVINO_SEXO_INVALIDO', f'Sexo "{sexo_txt}" no bovino {ident}.',
                             'Sexo deixado em branco; valor original no legado.', farm, 'bovinos', chave_reg)
            nasc_txt = texto(d.get('nascimento'))
            nasc = data_valida(nasc_txt)
            if nasc_txt and not nasc:
                ajustes.append('nascimento')
                self.relatar('ALERTA', 'BOVINO_NASCIMENTO_INVALIDO', f'Nascimento "{nasc_txt}" no bovino {ident}.',
                             'Data deixada em branco; valor original no legado.', farm, 'bovinos', chave_reg)
            elif nasc and nasc > date.today().isoformat():
                self.relatar('ALERTA', 'BOVINO_NASCIMENTO_FUTURO', f'Nascimento futuro ({nasc}) no bovino {ident}.',
                             'Migrado sem alteração; corrigir na ficha do animal.', farm, 'bovinos', chave_reg)
            try:
                peso = float(str(d.get('peso')).replace(',', '.'))
                peso = peso if peso > 0 else None
            except (TypeError, ValueError):
                peso = None
            if d.get('peso') not in (None, '') and peso is None:
                ajustes.append('peso')
                self.relatar('ALERTA', 'BOVINO_PESO_INVALIDO', f'Peso "{d.get("peso")}" no bovino {ident}.',
                             'Peso deixado em branco; valor original no legado.', farm, 'bovinos', chave_reg)
            extras = sorted(set(d) - CAMPOS_BOVINO_V3 - {'editar'})
            if extras:
                self.relatar('INFO', 'BOVINO_CAMPOS_EXTRAS', f'Campos fora do modelo no bovino {ident}: {extras}.',
                             'Não levados ao modelo relacional; preservados no legado.', farm, 'bovinos', chave_reg)
            sit = texto(d.get('situacao')) or 'Ativo'
            condicao = mapa_cond.get(sit)
            ativo, inativado_em, motivo_inat = 1, None, None
            if condicao is None:
                condicao, ativo, inativado_em = 'VIVO', 0, self.agora
                motivo_inat = f'Situação desconhecida na V3: "{sit}" — revisar'
                ajustes.append('situação')
                self.relatar('ERRO', 'BOVINO_SITUACAO_DESCONHECIDA', f'Situação "{sit}" no bovino {ident}.',
                             'Migrado com cadastro INATIVO para revisão manual.', farm, 'bovinos', chave_reg)
            elif sit == 'Falecido':
                self.relatar('INFO', 'BOVINO_SITUACAO_LEGADA', f'Situação "Falecido" no bovino {ident}.',
                             'Convertida para condição MORTO.', farm, 'bovinos', chave_reg)
            bid = novo_id()
            self.bovino_por_ref[(farm, ref)] = bid
            db.execute('INSERT INTO bovinos (id, fazenda_id, identificacao, marca, sexo, raca, data_nascimento, peso_kg, '
                       'pasto_id, condicao, ativo, inativado_em, motivo_inativacao, fonte, criado_em, atualizado_em) '
                       'VALUES (?,?,?,?,?,?,?,?,NULL,?,?,?,?,?,?,?)',
                       (bid, farm, ident, texto(d.get('marca')), sexo, texto(d.get('raca')), nasc, peso, condicao,
                        ativo, inativado_em, motivo_inat, 'MIGRACAO_V3', self.agora, self.agora))
            self.migrar_posicao(db, farm, bid, ident, d.get('pasto'), condicao == 'VIVO' and ativo == 1, chave_reg, ajustes)
            situacao = ('MIGRADO_INATIVO' if not ativo else 'MIGRADO_COM_AJUSTE' if ajustes else 'MIGRADO')
            self.guardar_legado('records', chave_reg, farm, 'bovinos', d, 'bovinos', bid, situacao)

    def migrar_posicao(self, db, farm, bid, ident, pasto_nome, ocupa_pasto, chave_reg, ajustes):
        nome = texto(pasto_nome)
        if not nome:
            return                                       # já estava pendente de alocação
        pid = self.pasto_por_nome.get((farm, chave_nome(nome)))
        if pid is None:
            ajustes.append('pasto')
            self.relatar('ERRO', 'BOVINO_PASTO_INEXISTENTE', f'Bovino {ident} vinculado ao pasto "{nome}", que não existe.',
                         'Animal migrado PENDENTE DE ALOCAÇÃO; nome original no legado.', farm, 'bovinos', chave_reg)
            return
        nome_real = db.execute('SELECT nome FROM pastos WHERE id=?', (pid,)).fetchone()[0]
        if nome_real != nome:
            self.relatar('INFO', 'BOVINO_PASTO_NOME_APROXIMADO',
                         f'Bovino {ident}: pasto "{nome}" associado a "{nome_real}" (maiúsculas/espaços).',
                         'Vínculo convertido para id.', farm, 'bovinos', chave_reg)
        if ocupa_pasto:
            db.execute("INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_destino_id, motivo, ocorrido_em, "
                       "data_movimentacao, fonte) VALUES (?,?,?,'MIGRACAO',?,?,?,NULL,'MIGRACAO_V3')",   # data real desconhecida
                       (novo_id(), farm, bid, pid, 'Posição herdada da V3', self.agora))
            db.execute('UPDATE bovinos SET pasto_id=? WHERE id=?', (pid, bid))
        else:
            db.execute("INSERT INTO movimentacoes (id, fazenda_id, bovino_id, tipo, pasto_origem_id, motivo, ocorrido_em, "
                       "data_movimentacao, fonte) VALUES (?,?,?,'MIGRACAO',?,?,?,NULL,'MIGRACAO_V3')",
                       (novo_id(), farm, bid, pid, 'Animal fora do rebanho mantinha pasto na V3; vaga liberada na migração',
                        self.agora))
            self.relatar('INFO', 'BOVINO_INATIVO_COM_PASTO', f'Bovino {ident} vendido/morto/inativo ainda ocupava "{nome}".',
                         'Vaga liberada; última posição registrada em movimentação de migração.', farm, 'bovinos', chave_reg)

    def resolver_bovino(self, db, farm, ref, kind, chave_registro):
        ref_txt = str(ref if ref is not None else '')
        if (farm, ref_txt) in self.bovino_por_ref:
            return self.bovino_por_ref[(farm, ref_txt)]
        bid = novo_id()
        ident = f'{texto(ref_txt) or "SEM-ID"} #sem-cadastro'
        db.execute('INSERT INTO bovinos (id, fazenda_id, identificacao, condicao, ativo, inativado_em, motivo_inativacao, '
                   'fonte, criado_em, atualizado_em) VALUES (?,?,?,?,0,?,?,?,?,?)',
                   (bid, farm, ident, 'VIVO', self.agora,
                    'Referenciado na V3 sem cadastro de bovino (criado na migração para preservar o histórico)',
                    'MIGRACAO_V3', self.agora, self.agora))
        self.bovino_por_ref[(farm, ref_txt)] = bid
        self.relatar('ERRO', 'BOVINO_INEXISTENTE', f'Registro de {kind} cita o animal "{ref_txt}", que não está cadastrado.',
                     f'Criado bovino INATIVO "{ident}" para preservar o vínculo.', farm, kind, chave_registro)
        return bid

    # ------------------------------------------------------------- vacinações
    def migrar_vacinacoes(self, db, records):
        pendentes: set = set()
        for x in records.get('vacinacoes', []):
            d, farm, chave_reg = x['d'], x['farm'], x['chave']
            bid = self.resolver_bovino(db, farm, d.get('animal'), 'vacinacoes', chave_reg)
            tid = self.resolver_vacina(db, farm, d.get('vacina'), chave_reg)
            prev_txt, apl_txt = texto(d.get('dataPrevista')), texto(d.get('dataAplicacao'))
            prev, apl = data_valida(prev_txt), data_valida(apl_txt)
            obs: list[str] = []
            if prev_txt and not prev:
                obs.append(f'Data prevista inválida na V3: {prev_txt}')
            if apl_txt and not apl:
                obs.append(f'Data de aplicação inválida na V3: {apl_txt}')
            st_v3 = texto(d.get('status'))
            status, cancel, motivo = None, None, None
            if st_v3 == 'Em dia':
                status = 'APLICADA'
                if not apl:
                    self.relatar('ALERTA', 'VACINACAO_SEM_DATA_APLICACAO', 'Vacinação "Em dia" sem data de aplicação.',
                                 'Migrada como APLICADA sem data (permitido só para legado).', farm, 'vacinacoes', chave_reg)
                apl_final = apl
            else:
                apl_final = None
                if apl:
                    obs.append(f'Data de aplicação na V3: {apl}')
                if st_v3 == 'Pendente' and prev and (bid, tid) not in pendentes:
                    status = 'PENDENTE'
                    pendentes.add((bid, tid))
                else:
                    status, cancel = 'CANCELADA', self.agora
                    if st_v3 != 'Pendente':
                        motivo = f'Status desconhecido na V3: "{st_v3}"'
                        self.relatar('ERRO', 'VACINACAO_STATUS_DESCONHECIDO', motivo, 'Migrada como CANCELADA.',
                                     farm, 'vacinacoes', chave_reg)
                    elif not prev:
                        motivo = 'Agendamento da V3 sem data prevista válida'
                        self.relatar('ERRO', 'VACINACAO_SEM_DATA_PREVISTA', motivo, 'Migrada como CANCELADA.',
                                     farm, 'vacinacoes', chave_reg)
                    else:
                        motivo = 'Agendamento pendente duplicado na V3'
                        self.relatar('ALERTA', 'VACINACAO_PENDENTE_DUPLICADA', motivo,
                                     'Mantido o primeiro; este migrado como CANCELADO.', farm, 'vacinacoes', chave_reg)
            vid = self.id_preservado('vacinacoes', x['id'])
            db.execute('INSERT INTO vacinacoes (id, fazenda_id, bovino_id, tipo_vacina_id, status, data_prevista, '
                       'data_aplicacao, observacoes, cancelado_em, motivo_cancelamento, fonte, criado_em, atualizado_em) '
                       'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (vid, farm, bid, tid, status, prev, apl_final, '; '.join(obs) or None, cancel, motivo,
                        'MIGRACAO_V3', self.agora, self.agora))
            self.guardar_legado('records', chave_reg, farm, 'vacinacoes', d, 'vacinacoes', vid,
                                'MIGRADO_COM_AJUSTE' if (obs or motivo) else 'MIGRADO')

    # --------------------------------------------------------------- manejos
    def migrar_manejos(self, db, records):
        for x in records.get('manejo', []):
            d, farm, chave_reg = x['d'], x['farm'], x['chave']
            data_m = data_valida(d.get('dataAplicacao'))
            if not data_m:
                self.relatar('ERRO', 'MANEJO_SEM_DATA', f'Manejo sem data válida ("{d.get("dataAplicacao")}").',
                             'Não migrado ao modelo relacional; preservado no legado.', farm, 'manejo', chave_reg)
                self.guardar_legado('records', chave_reg, farm, 'manejo', d, None, None, 'PRESERVADO_SOMENTE_LEGADO')
                continue
            bid = self.resolver_bovino(db, farm, d.get('animal'), 'manejo', chave_reg)
            categoria, descricao = texto(d.get('categoria')), texto(d.get('descricao')) or '(sem descrição na V3)'
            situacao = 'MIGRADO'
            if categoria not in CATEGORIAS_MANEJO:
                self.relatar('ALERTA', 'MANEJO_CATEGORIA_DESCONHECIDA', f'Categoria "{categoria}".',
                             'Migrado como "Outro"; categoria original na descrição.', farm, 'manejo', chave_reg)
                descricao, categoria, situacao = f'[{categoria}] {descricao}', 'Outro', 'MIGRADO_COM_AJUSTE'
            email = texto(d.get('responsavel'))
            uid = self.usuario_da_fazenda(email, farm)
            if email and not uid:
                self.relatar('INFO', 'RESPONSAVEL_INEXISTENTE', f'Responsável "{email}" não encontrado na fazenda.',
                             'E-mail preservado como texto.', farm, 'manejo', chave_reg)
            mid = self.id_preservado('manejos', x['id'])
            db.execute('INSERT INTO manejos (id, fazenda_id, bovino_id, categoria, descricao, data_manejo, registrado_por, '
                       'responsavel_email, fonte, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?)',
                       (mid, farm, bid, categoria, descricao, data_m, uid, email, 'MIGRACAO_V3', self.agora))
            self.guardar_legado('records', chave_reg, farm, 'manejo', d, 'manejos', mid, situacao)

    # ------------------------------------------------------------- atividades
    def migrar_atividades(self, db, records):
        for x in records.get('tarefas', []):
            d, farm, chave_reg = x['d'], x['farm'], x['chave']
            email = texto(d.get('responsavel'))
            uid = self.usuario_da_fazenda(email, farm)
            situacao = 'MIGRADO'
            if not uid:
                situacao = 'MIGRADO_COM_AJUSTE'
                self.relatar('ALERTA', 'ATIVIDADE_SEM_RESPONSAVEL', f'Responsável "{email}" não encontrado na fazenda.',
                             'Atividade migrada sem responsável; e-mail preservado como texto.', farm, 'tarefas', chave_reg)
            st = texto(d.get('status'))
            status = {'Pendente': 'PENDENTE', 'Concluída': 'CONCLUIDA'}.get(st)
            if status is None:
                status, situacao = 'PENDENTE', 'MIGRADO_COM_AJUSTE'
                self.relatar('ALERTA', 'ATIVIDADE_STATUS_DESCONHECIDO', f'Status "{st}".', 'Migrada como PENDENTE.',
                             farm, 'tarefas', chave_reg)
            prazo = data_valida(d.get('prazo'))
            if d.get('prazo') and not prazo:
                situacao = 'MIGRADO_COM_AJUSTE'
                self.relatar('ALERTA', 'ATIVIDADE_PRAZO_INVALIDO', f'Prazo "{d.get("prazo")}".',
                             'Prazo deixado em branco; valor original no legado.', farm, 'tarefas', chave_reg)
            aid = self.id_preservado('atividades', x['id'])
            db.execute('INSERT INTO atividades (id, fazenda_id, descricao, responsavel_id, responsavel_email, prazo, status, '
                       'concluida_em, fonte, criado_em, atualizado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (aid, farm, texto(d.get('descricao')) or '(sem descrição na V3)', uid, email, prazo, status,
                        self.agora if status == 'CONCLUIDA' else None, 'MIGRACAO_V3', self.agora, self.agora))
            self.guardar_legado('records', chave_reg, farm, 'tarefas', d, 'atividades', aid, situacao)
        if any(x['d'].get('status') == 'Concluída' for x in records.get('tarefas', [])):
            self.relatar('INFO', 'ATIVIDADE_DATA_CONCLUSAO', 'A V3 não guarda a data de conclusão das tarefas.',
                         'concluida_em preenchido com o instante da migração.', kind='tarefas')

    # ------------------------------------------------------------- histórico
    def migrar_historico(self, db, records):
        for x in records.get('historico', []):
            d, farm, chave_reg = x['d'], x['farm'], x['chave']
            ref = texto(d.get('animal'))
            bid = self.bovino_por_ref.get((farm, ref)) if ref else None
            ref_legada = ref if ref and not bid else None
            data_txt = texto(d.get('data')) or ''
            try:
                ocorrido = datetime.strptime(data_txt, '%Y-%m-%d %H:%M').strftime('%Y-%m-%dT%H:%M:00')
            except ValueError:
                ocorrido = self.agora
                self.relatar('ALERTA', 'HISTORICO_DATA_INVALIDA', f'Data "{data_txt}" no histórico.',
                             'Usado o instante da migração; valor original no legado.', farm, 'historico', chave_reg)
            email = texto(d.get('responsavel'))
            hid = self.id_preservado('historico', x['id'])
            db.execute('INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, usuario_id, '
                       'responsavel_email, referencia_legada, ocorrido_em, fonte) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (hid, farm, bid, 'V3_' + (texto(d.get('evento')) or 'evento').upper(),
                        texto(d.get('descricao')) or '(sem descrição na V3)', texto(d.get('evento')),
                        self.usuario_da_fazenda(email, farm), email, ref_legada, ocorrido, 'MIGRACAO_V3'))
            self.guardar_legado('records', chave_reg, farm, 'historico', d, 'historico', hid, 'MIGRADO')
        if records.get('historico'):
            self.relatar('INFO', 'HISTORICO_FUSO_INDEFINIDO',
                         'Datas do histórico da V3 usam o relógio do servidor (fuso não registrado).',
                         'Migradas sem sufixo Z; novos eventos usam UTC.', kind='historico')

    def migrar_kinds_desconhecidos(self, records):
        for kind, lista in records.items():
            if kind in KINDS_CONHECIDOS:
                continue
            for x in lista:
                self.guardar_legado('records', x['chave'], x['farm'], kind, x['d'], None, None, 'PRESERVADO_SOMENTE_LEGADO')
            self.relatar('ALERTA', 'KIND_DESCONHECIDO', f'{len(lista)} registro(s) do tipo "{kind}" sem equivalente na V4.',
                         'Preservados apenas no legado.', kind=kind)

    # ---------------------------------------------------------- verificações
    def verificar_capacidade(self, db):
        for pid, farm, nome, cap, ocup in db.execute(
                'SELECT p.id, p.fazenda_id, p.nome, p.capacidade, count(b.id) FROM pastos p '
                'JOIN bovinos b ON b.pasto_id = p.id GROUP BY p.id HAVING count(b.id) > p.capacidade').fetchall():
            self.relatar('ALERTA', 'PASTO_ACIMA_DA_CAPACIDADE', f'Pasto "{nome}" com {ocup} animais para capacidade {cap}.',
                         'Nenhum animal foi removido; novas entradas ficarão bloqueadas até regularizar.', farm, 'pastos', pid)

    def gravar_rastreabilidade(self, db):
        db.executemany('INSERT INTO legado_registros_v3 VALUES (?,?,?,?,?,?,?,?)', self.legado)
        db.executemany('INSERT INTO migracao_inconsistencias (severidade, codigo, fazenda_id, kind, registro_origem, '
                       'descricao, acao_tomada) VALUES (:severidade,:codigo,:fazenda_id,:kind,:registro_origem,'
                       ':descricao,:acao_tomada)', self.inconsistencias)
        for (fid,) in db.execute('SELECT id FROM fazendas').fetchall():
            db.execute("INSERT INTO auditoria (fazenda_id, entidade, registro_id, acao, dados_novos, ocorrido_em) "
                       "VALUES (?, 'fazendas', ?, 'MIGRAR', ?, ?)",
                       (fid, fid, json.dumps({'execucao': self.execucao_id, 'versao_script': VERSAO_SCRIPT}), self.agora))

    def validar(self, db, v3) -> dict:
        v = {}
        v['integrity_check'] = db.execute('PRAGMA integrity_check').fetchone()[0]
        v['foreign_key_check'] = len(db.execute('PRAGMA foreign_key_check').fetchall())
        total_origem = sum(v3.execute(f'SELECT count(*) FROM {t}').fetchone()[0]
                           for t in ('users', 'sessions', 'invites', 'records'))
        total_legado = db.execute('SELECT count(*) FROM legado_registros_v3').fetchone()[0]
        v['linhas_origem'] = total_origem
        v['linhas_no_legado'] = total_legado
        v['todas_as_linhas_preservadas'] = total_origem == total_legado
        v['bovinos_alocados_sem_movimentacao'] = db.execute(
            'SELECT count(*) FROM bovinos b WHERE pasto_id IS NOT NULL AND NOT EXISTS '
            '(SELECT 1 FROM movimentacoes m WHERE m.bovino_id=b.id AND m.pasto_destino_id=b.pasto_id)').fetchone()[0]
        v['bovinos_fora_do_rebanho_com_pasto'] = db.execute(
            "SELECT count(*) FROM bovinos WHERE pasto_id IS NOT NULL AND (ativo=0 OR condicao<>'VIVO')").fetchone()[0]
        v['vinculos_entre_fazendas'] = db.execute(
            'SELECT (SELECT count(*) FROM bovinos b JOIN pastos p ON p.id=b.pasto_id WHERE p.fazenda_id<>b.fazenda_id)'
            ' + (SELECT count(*) FROM vacinacoes v JOIN bovinos b ON b.id=v.bovino_id WHERE b.fazenda_id<>v.fazenda_id)'
            ' + (SELECT count(*) FROM manejos m JOIN bovinos b ON b.id=m.bovino_id WHERE b.fazenda_id<>m.fazenda_id)'
        ).fetchone()[0]
        falhas = [k for k, ok in (('integrity_check', v['integrity_check'] == 'ok'),
                                  ('foreign_key_check', v['foreign_key_check'] == 0),
                                  ('todas_as_linhas_preservadas', v['todas_as_linhas_preservadas']),
                                  ('bovinos_alocados_sem_movimentacao', v['bovinos_alocados_sem_movimentacao'] == 0),
                                  ('bovinos_fora_do_rebanho_com_pasto', v['bovinos_fora_do_rebanho_com_pasto'] == 0),
                                  ('vinculos_entre_fazendas', v['vinculos_entre_fazendas'] == 0)) if not ok]
        if falhas:
            raise ErroMigracao(f'Validação pós-migração falhou: {falhas} — {v}')
        return v

    # -------------------------------------------------------------- relatório
    def montar_relatorio(self, db, sha, tamanho, validacao, resultado) -> dict:
        tabelas = ['fazendas', 'usuarios', 'funcionarios', 'sessoes', 'convites', 'pastos', 'bovinos', 'movimentacoes', 'tipos_vacina',
                   'vacinacoes', 'manejos', 'atividades', 'historico']
        return {
            'execucao_id': self.execucao_id, 'versao_script': VERSAO_SCRIPT, 'resultado': resultado,
            'iniciada_em': self.agora, 'concluida_em': agora_iso(),
            'origem': {'arquivo': str(self.origem.resolve()), 'sha256': sha, 'bytes': tamanho,
                       'linhas': dict(sorted(self.contagem_origem.items()))},
            'destino': str(self.destino.resolve()),
            'destino_linhas': {t: db.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in tabelas},
            'legado_por_situacao': dict(db.execute('SELECT situacao, count(*) FROM legado_registros_v3 GROUP BY 1').fetchall()),
            'bovinos_por_situacao_alocacao': dict(db.execute(
                'SELECT situacao_alocacao, count(*) FROM bovinos GROUP BY 1').fetchall()),
            'validacao': validacao,
            'inconsistencias_por_severidade': dict(Counter(i['severidade'] for i in self.inconsistencias)),
            'inconsistencias_por_codigo': dict(Counter(i['codigo'] for i in self.inconsistencias).most_common()),
            'inconsistencias': self.inconsistencias,
        }

    def escrever_relatorio(self, r: dict):
        base = str(self.destino)
        Path(base + '.relatorio_migracao.json').write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        linhas = [f'# Relatório de migração V3 → V4', '',
                  f'- Execução: `{r["execucao_id"]}` (script {r["versao_script"]})',
                  f'- Resultado: **{r["resultado"]}**',
                  f'- Origem: `{r["origem"]["arquivo"]}` — SHA-256 `{r["origem"]["sha256"]}` ({r["origem"]["bytes"]} bytes)',
                  f'- Destino: `{r["destino"]}`', '', '## Linhas na origem', '',
                  '| Origem | Linhas |', '|---|---|',
                  *[f'| {k} | {v} |' for k, v in r['origem']['linhas'].items()], '',
                  '## Linhas no destino', '', '| Tabela | Linhas |', '|---|---|',
                  *[f'| {k} | {v} |' for k, v in r['destino_linhas'].items()], '',
                  '## Validação', '', *[f'- {k}: `{v}`' for k, v in r['validacao'].items()], '',
                  '## Inconsistências', '', '| Severidade | Código | Fazenda | Registro | Descrição | Ação |',
                  '|---|---|---|---|---|---|',
                  *[f'| {i["severidade"]} | {i["codigo"]} | {i["fazenda_id"] or ""} | {i["registro_origem"] or ""} | '
                    f'{i["descricao"]} | {i["acao_tomada"]} |'.replace('\n', ' ') for i in r['inconsistencias']]]
        if not r['inconsistencias']:
            linhas.append('Nenhuma inconsistência encontrada.')
        Path(base + '.relatorio_migracao.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description='Migra o banco da V3 para o modelo relacional V4 (sem alterar a origem).')
    p.add_argument('--origem', required=True, type=Path, help='Banco da V3 (dados.sqlite3). Aberto somente leitura.')
    p.add_argument('--destino', required=True, type=Path, help='Novo arquivo V4. Não pode existir.')
    a = p.parse_args(argv)
    if a.origem.resolve() == a.destino.resolve():
        print('ERRO: origem e destino não podem ser o mesmo arquivo.', file=sys.stderr)
        return 2
    try:
        r = Migrador(a.origem, a.destino).executar()
    except ErroMigracao as e:
        print(f'MIGRAÇÃO ABORTADA (origem intacta, destino não criado): {e}', file=sys.stderr)
        return 1
    print(f'{r["resultado"]}: {a.destino}')
    print('Inconsistências:', r['inconsistencias_por_severidade'] or 'nenhuma')
    print('Relatório:', str(a.destino) + '.relatorio_migracao.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())
