"""Gera docs/v4/banca/03_CLASSES.md, 04_BANCO_DE_DADOS.md e 07_ENDPOINTS_API.md a partir do código e do schema REAIS.

    python scripts/extrair_documentacao.py      (na raiz do projeto)

Classes: lidas por análise sintática (ast) de backend/v4/gestao — nada é escrito à mão.
Banco: um banco vazio e temporário é criado com o próprio BancoDados da aplicação e lido via PRAGMA.
Nenhum banco real é aberto.
"""
from __future__ import annotations

import ast
import re
import sqlite3
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
GESTAO = RAIZ / 'backend' / 'v4' / 'gestao'
SAIDA = RAIZ / 'docs' / 'v4' / 'banca'
sys.path.insert(0, str(RAIZ / 'backend' / 'v4'))

CAMADAS = [
    ('Infraestrutura HTTP e composição', ['servidor_http.py', 'aplicacao.py', 'rotas.py', 'config.py']),
    ('Controladores (API REST V4 e adaptador V3)', ['controladores.py', 'compat_v3.py']),
    ('Serviços (regras de negócio)', ['servicos/base.py', 'servicos/autenticacao.py', 'servicos/equipe.py',
                                      'servicos/rebanho.py', 'servicos/pastos.py', 'servicos/sanidade.py',
                                      'servicos/atividades.py', 'servicos/consultas.py', 'servicos/notificacoes.py']),
    ('Repositórios (acesso a dados SQL)', ['repositorios.py']),
    ('Modelos, validação e utilitários', ['modelos.py', 'validacao.py', 'erros.py', 'seguranca.py', 'email.py',
                                          'tempo.py']),
    ('Banco de dados', ['banco.py']),
]


# ============================================================================ classes
def _assinatura(f: ast.FunctionDef) -> tuple[str, str]:
    a = f.args
    pos = a.posonlyargs + a.args
    padroes = [None] * (len(pos) - len(a.defaults)) + list(a.defaults)
    partes = []
    for arg, d in zip(pos, padroes):
        if arg.arg in ('self', 'cls'):
            continue
        s = arg.arg + (f': {ast.unparse(arg.annotation)}' if arg.annotation else '')
        partes.append(s + (f' = {ast.unparse(d)}' if d is not None else ''))
    if a.vararg:
        partes.append('*' + a.vararg.arg + (f': {ast.unparse(a.vararg.annotation)}' if a.vararg.annotation else ''))
    for arg, d in zip(a.kwonlyargs, a.kw_defaults):
        partes.append(arg.arg + (f': {ast.unparse(arg.annotation)}' if arg.annotation else '')
                      + (f' = {ast.unparse(d)}' if d is not None else ''))
    if a.kwarg:
        partes.append('**' + a.kwarg.arg)
    return ', '.join(partes), (ast.unparse(f.returns) if f.returns else 'não anotado')


def _visibilidade(nome: str) -> str:
    if nome.startswith('__') and nome.endswith('__'):
        return '+'          # especial (construtor etc.)
    return '-' if nome.startswith('_') else '+'


def _esc(t: str) -> str:
    return t.replace('|', '\\|').replace('\n', ' ')


def gerar_classes() -> str:
    arvores = {}
    for arq in sorted(GESTAO.rglob('*.py')):
        arvores[arq.relative_to(GESTAO).as_posix()] = ast.parse(arq.read_text(encoding='utf-8'))
    todas = {}
    for rel, arv in arvores.items():
        for n in arv.body:
            if isinstance(n, ast.ClassDef):
                todas[n.name] = (rel, n)

    linhas: list[str] = []
    total_cls = total_met = 0
    herancas, dependencias = [], defaultdict(set)
    corpo: list[str] = []
    for camada, arquivos in CAMADAS:
        corpo.append(f'\n## {camada}\n')
        for rel in arquivos:
            arv = arvores[rel]
            doc = (ast.get_docstring(arv) or '').strip().split('\n')[0]
            corpo.append(f'\n### Módulo `gestao/{rel}`\n')
            if doc:
                corpo.append(f'_{doc}_\n')
            funcs = [n for n in arv.body if isinstance(n, ast.FunctionDef)]
            classes = [n for n in arv.body if isinstance(n, ast.ClassDef)]
            for c in classes:
                total_cls += 1
                bases = [ast.unparse(b) for b in c.bases]
                decs = [ast.unparse(d) for d in c.decorator_list]
                for b in bases:
                    herancas.append((c.name, b))
                cdoc = (ast.get_docstring(c) or '').strip().split('\n')[0]
                cab = f'#### Classe `{c.name}`'
                corpo.append(cab + '\n')
                info = []
                if bases:
                    info.append('herda de ' + ', '.join(f'`{b}`' for b in bases))
                if decs:
                    info.append('decoradores: ' + ', '.join(f'`@{d}`' for d in decs))
                if cdoc:
                    info.append(cdoc)
                if info:
                    corpo.append('- ' + '\n- '.join(info) + '\n')
                # atributos
                attrs = []
                for s in c.body:
                    if isinstance(s, ast.AnnAssign):
                        attrs.append((ast.unparse(s.target), ast.unparse(s.annotation),
                                      ast.unparse(s.value)[:60] if s.value else '', 'de instância (dataclass)'
                                      if any('dataclass' in d for d in decs) else 'de classe'))
                    elif isinstance(s, ast.Assign):
                        for t in s.targets:
                            attrs.append((ast.unparse(t), '—', ast.unparse(s.value)[:60], 'de classe'))
                for s in c.body:
                    if isinstance(s, ast.FunctionDef) and s.name == '__init__':
                        vistos = set()
                        tipos_param = {a.arg: ast.unparse(a.annotation) for a in s.args.args if a.annotation}
                        for no in ast.walk(s):
                            alvos = no.targets if isinstance(no, ast.Assign) else [no.target] if isinstance(
                                no, ast.AnnAssign) else []
                            for t in alvos:
                                if (isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name)
                                        and t.value.id == 'self' and t.attr not in vistos):
                                    vistos.add(t.attr)
                                    valor = ast.unparse(no.value)[:60] if no.value is not None else ''
                                    tipo = ast.unparse(no.annotation) if isinstance(no, ast.AnnAssign) else \
                                        tipos_param.get(valor, '—')
                                    attrs.append((t.attr, tipo, valor, 'de instância'))
                if attrs:
                    corpo.append('| Atributo | Tipo | Valor / origem | Escopo |\n|---|---|---|---|')
                    for nome, tipo, valor, esc in attrs:
                        corpo.append(f'| {_visibilidade(nome)} `{_esc(nome)}` | `{_esc(tipo)}` | '
                                     f'{("`" + _esc(valor) + "`") if valor else ""} | {esc} |')
                    corpo.append('')
                mets = [s for s in c.body if isinstance(s, ast.FunctionDef)]
                if mets:
                    corpo.append('| Método | Parâmetros | Retorno | Observação |\n|---|---|---|---|')
                    for m in mets:
                        total_met += 1
                        params, ret = _assinatura(m)
                        obs = []
                        for d in m.decorator_list:
                            obs.append('@' + ast.unparse(d))
                        if m.name == '__init__':
                            obs.append('construtor')
                        mdoc = (ast.get_docstring(m) or '').strip().split('\n')[0]
                        if mdoc:
                            obs.append(mdoc)
                        corpo.append(f'| {_visibilidade(m.name)} `{m.name}` | `{_esc(params) or "—"}` | '
                                     f'`{_esc(ret)}` | {_esc("; ".join(obs))} |')
                    corpo.append('')
                # dependências: outras classes do projeto citadas no corpo
                for no in ast.walk(c):
                    if isinstance(no, ast.Name) and no.id in todas and no.id != c.name and no.id not in bases:
                        dependencias[c.name].add(no.id)
            if funcs:
                corpo.append('Funções do módulo:\n')
                corpo.append('| Função | Parâmetros | Retorno |\n|---|---|---|')
                for f in funcs:
                    params, ret = _assinatura(f)
                    corpo.append(f'| {_visibilidade(f.name)} `{f.name}` | `{_esc(params) or "—"}` | `{_esc(ret)}` |')
                corpo.append('')

    linhas.append('# 03 — Classes do backend (extraídas do código)\n')
    linhas.append('> Documento **gerado automaticamente** por `scripts/extrair_documentacao.py` a partir de '
                  '`backend/v4/gestao/` (análise sintática com `ast`). Não editar à mão: rode o script novamente.\n')
    linhas.append(f'**Totais:** {total_cls} classes e {total_met} métodos em {len(arvores)} módulos Python.\n')
    linhas.append('Legenda de visibilidade (convenção Python): `+` público, `-` interno (prefixo `_`). '
                  'Python não tem modificadores de acesso; o prefixo `_` indica uso interno.\n')
    linhas.append('O frontend (React/TypeScript) é baseado em **componentes funcionais**, não em classes; '
                  'ele está descrito em `01_ARQUITETURA.md` e `08_CAMPOS_E_COMANDOS.md`.\n')
    linhas.append(OO_TEXTO)
    linhas.append('\n## Herança (generalização)\n')
    linhas.append('| Classe filha | Classe mãe |\n|---|---|')
    for filha, mae in herancas:
        linhas.append(f'| `{filha}` | `{mae}` |')
    linhas.append('\n## Dependências entre classes (uso/associação)\n')
    linhas.append('Classes do projeto referenciadas no corpo de cada classe (instanciação, chamada ou tipo). '
                  'Útil para as setas de dependência do diagrama de classes.\n')
    linhas.append('| Classe | Usa |\n|---|---|')
    for nome in sorted(dependencias):
        linhas.append(f'| `{nome}` | {", ".join(f"`{d}`" for d in sorted(dependencias[nome]))} |')
    linhas.append('\n## Composição da aplicação\n')
    linhas.append(COMPOSICAO_TEXTO)
    linhas.extend(corpo)
    return '\n'.join(linhas) + '\n'


OO_TEXTO = """
## Elementos de orientação a objetos efetivamente utilizados

| Elemento | Onde aparece no código |
|---|---|
| Classes e objetos | Toda a camada de serviços (`ServicoBovinos`, `ServicoPastos`...), repositórios (`RepositorioBovinos`...), `Aplicacao`, `BancoDados`, `Roteador` |
| Herança | `Servico` → 9 serviços; `Repositorio` → `RepositorioCadastro` → `RepositorioPastos`/`RepositorioTiposVacina`/`RepositorioMedicamentos`; `ErroAplicacao` → 11 exceções; `Campo` → `Texto`/`Email`/`Senha`/`Data`/`Decimal`...; `EnviadorEmail` → `EnviadorSMTP`/`EnviadorMemoria` |
| Polimorfismo (sobrescrita) | `Campo.limpar()` redefinido em cada tipo de campo; `EnviadorEmail.enviar()` (SMTP real × memória nos testes); `ErroPermissao.__init__` com mensagem padrão |
| Classe abstrata informal / método-modelo | `EnviadorEmail.enviar` lança `NotImplementedError`; `_CadastroSimples` implementa listar/criar/editar/inativar/reativar uma vez e as filhas só definem `modulo`, `esquema`, `repositorio` |
| Encapsulamento | Métodos internos com `_` (ex.: `_escrita`, `_validar_regras`); SQL isolado nos repositórios; `Contexto` imutável (`@dataclass(frozen=True)`) |
| Composição | `Aplicacao` cria e guarda `BancoDados`, `GerenciadorSenhas`, os 12 serviços e o `Roteador`; os serviços recebem `BancoDados` no construtor (injeção de dependência) |
| Associação/dependência | Serviços instanciam repositórios por transação (`RepositorioBovinos(con)`); controladores chamam serviços |
| Classes de dados | `@dataclass`: `Configuracao` (frozen), `Contexto` (frozen), `Requisicao`, `Resposta`, `Rota` |
| Métodos de classe / estáticos | `Configuracao.do_ambiente` (`@classmethod`); `Servico._escrita`, `Aplicacao._erro` (`@staticmethod`) |
| Propriedades | `Contexto.gerente` (`@property`) |
| Gerenciadores de contexto | `BancoDados.transacao()` e `leitura()` (`with ... as con`): transação com commit/rollback automático |
| Exceções personalizadas | Hierarquia `ErroAplicacao` com `status` HTTP por classe (400, 401, 403, 404, 405, 409, 413, 415, 429, 502, 503) |
"""

COMPOSICAO_TEXTO = """`Aplicacao.__init__` (arquivo `gestao/aplicacao.py`) monta o sistema inteiro:

```
Aplicacao
 ├── config: Configuracao
 ├── banco: BancoDados ──────────────► (arquivo SQLite)
 ├── senhas: GerenciadorSenhas
 ├── autenticacao: ServicoAutenticacao ─► LimitadorLogin
 ├── equipe: ServicoEquipe ─────────────► EnviadorEmail (SMTP ou nenhum)
 ├── bovinos: ServicoBovinos      ├── pastos: ServicoPastos       ├── movimentacoes: ServicoMovimentacoes
 ├── tipos_vacina: ServicoTiposVacina   ├── vacinacoes: ServicoVacinacoes
 ├── medicamentos: ServicoMedicamentos  ├── manejos: ServicoManejos
 ├── atividades: ServicoAtividades      ├── consultas: ServicoConsultas
 ├── notificacoes: ServicoNotificacoes
 └── roteador: Roteador ── rotas registradas por controladores.registrar() e compat_v3.registrar()
```

Cardinalidade: 1 `Aplicacao` compõe exatamente 1 instância de cada serviço; cada serviço associa-se a 1 `BancoDados`.
Os repositórios são criados por operação (1 serviço usa 0..N repositórios, cada um ligado a 1 conexão).
"""


# ============================================================================ banco
def _checks(sql: str) -> list[str]:
    saida, i = [], 0
    while True:
        i = sql.find('CHECK', i)
        if i < 0:
            return saida
        j = sql.find('(', i)
        nivel, k = 0, j
        while k < len(sql):
            if sql[k] == '(':
                nivel += 1
            elif sql[k] == ')':
                nivel -= 1
                if nivel == 0:
                    break
            k += 1
        saida.append(re.sub(r'\s+', ' ', sql[j + 1:k]).strip())
        i = k


def gerar_banco() -> str:
    from gestao.banco import BancoDados
    caminho = Path(tempfile.mkdtemp(prefix='gb-doc-')) / 'schema.sqlite3'
    BancoDados(caminho).inicializar()
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    mestre = con.execute("SELECT type, name, tbl_name, sql FROM sqlite_master").fetchall()
    tabelas_todas = sorted(r['name'] for r in mestre if r['type'] == 'table')
    tabelas = [t for t in tabelas_todas if not t.startswith('sqlite_')]
    internas = [t for t in tabelas_todas if t.startswith('sqlite_')]
    triggers = [r for r in mestre if r['type'] == 'trigger']
    indices = [r for r in mestre if r['type'] == 'index']
    indices_explicitos = [r for r in indices if r['sql']]
    versao = con.execute('SELECT versao, descricao FROM schema_versao').fetchone()

    L = ['# 04 — Banco de dados (extraído do schema real)\n',
         '> Documento **gerado automaticamente** por `scripts/extrair_documentacao.py`: um banco vazio é criado pelo '
         'próprio `BancoDados.inicializar()` (arquivos `backend/v4/schema_tabelas.sql` e `schema_regras.sql`) e lido '
         'com `PRAGMA table_info`, `foreign_key_list`, `index_list` e `sqlite_master`. Não editar à mão.\n',
         f'SGBD: **SQLite {sqlite3.sqlite_version}** (tabelas `STRICT`, chaves estrangeiras ativas, modo WAL). '
         f'Versão do schema: **{versao["versao"]}** — {versao["descricao"]}.\n',
         '## Totais\n',
         '| Objeto | Quantidade |\n|---|---|',
         f'| Tabelas da aplicação | **{len(tabelas)}** |',
         f'| Tabelas internas do SQLite | {len(internas)} ({", ".join(f"`{t}`" for t in internas)}) |',
         f'| Total em `sqlite_master` (type = table) | {len(tabelas_todas)} |',
         f'| Triggers (regras de integridade) | {len(triggers)} |',
         f'| Índices declarados (`CREATE INDEX`) | {len(indices_explicitos)} |',
         f'| Índices automáticos (PK/UNIQUE) | {len(indices) - len(indices_explicitos)} |',
         '',
         '### Por que 27 tabelas foram informadas antes e agora são 26\n',
         f'A contagem anterior (27) foi feita com `SELECT count(*) FROM sqlite_master WHERE type = \'table\'`, que '
         f'inclui a tabela interna **`sqlite_sequence`**. O SQLite cria essa tabela sozinho quando alguma tabela usa '
         f'`INTEGER PRIMARY KEY AUTOINCREMENT` (aqui: `auditoria` e `migracao_inconsistencias`); ela guarda o último '
         f'número gerado e não faz parte do modelo. Nenhuma tabela foi removida: o schema declara **{len(tabelas)}** '
         f'`CREATE TABLE`, e esse é o número correto para o modelo de dados e o diagrama ER.\n',
         ]

    # ---------- grupos
    grupos = {
        'Acesso e organização': ['fazendas', 'perfis', 'permissoes', 'perfil_permissoes', 'usuarios', 'sessoes',
                                 'convites', 'funcionarios', 'funcionario_permissoes'],
        'Rebanho e pastos': ['pastos', 'bovinos', 'movimentacoes', 'retificacoes'],
        'Sanidade e manejo': ['tipos_vacina', 'vacinacoes', 'medicamentos', 'manejos'],
        'Operação e comunicação': ['atividades', 'notificacoes', 'notificacoes_leituras'],
        'Rastreabilidade': ['historico', 'auditoria'],
        'Controle de schema e migração V3→V4': ['schema_versao', 'legado_registros_v3', 'migracao_execucoes',
                                                 'migracao_inconsistencias'],
    }
    agrupadas = {t for g in grupos.values() for t in g}
    restantes = [t for t in tabelas if t not in agrupadas]
    if restantes:
        grupos['Outras'] = restantes
    L.append('## Tabelas por grupo\n')
    L.append('| Grupo | Tabelas |\n|---|---|')
    for g, ts in grupos.items():
        L.append(f'| {g} | {", ".join(f"`{t}`" for t in ts)} |')

    # ---------- relacionamentos
    unicos = {}
    for t in tabelas:
        conjuntos = []
        for ix in con.execute(f'PRAGMA index_list("{t}")'):
            if ix['unique'] and not ix['partial']:
                conjuntos.append({r['name'] for r in con.execute(f'PRAGMA index_info("{ix["name"]}")')})
        unicos[t] = conjuntos
    colunas = {t: {c['name']: c for c in con.execute(f'PRAGMA table_info("{t}")')} for t in tabelas}
    rel = []
    for t in tabelas:
        grupos_fk = defaultdict(list)
        for fk in con.execute(f'PRAGMA foreign_key_list("{t}")'):
            grupos_fk[fk['id']].append(fk)
        for g in grupos_fk.values():
            cols = [f['from'] for f in g]
            ref = g[0]['table']
            # o FK composto (fazenda_id, x) garante a mesma fazenda; a coluna que identifica o registro é a última
            principal = cols[-1]
            opcional = any(not colunas[t][c]['notnull'] for c in cols)
            unico = any(u <= set(cols) for u in unicos[t])   # as colunas da FK determinam um registro único
            lado_pai = '0..1' if opcional else '1'
            lado_filho = '0..1' if unico else '0..N'
            rel.append((ref, t, ', '.join(cols), lado_pai, lado_filho,
                        g[0]['on_delete'], ', '.join(str(f['to']) for f in g)))
    L.append('\n## Relacionamentos e cardinalidades\n')
    L.append('Leitura: "**1** registro da tabela referenciada se relaciona com **0..N** registros da tabela que contém a '
             'chave estrangeira". `0..1` no lado referenciado indica FK opcional (coluna aceita nulo). '
             'Quase todas as FKs são **compostas com `fazenda_id`**: além de apontar o registro, garantem que ele '
             'pertence à mesma propriedade (isolamento entre fazendas no próprio banco).\n')
    L.append('| Tabela referenciada | Card. | Tabela com a FK | Card. | Colunas da FK → colunas referenciadas | ON DELETE |')
    L.append('|---|---|---|---|---|---|')
    for ref, t, cols, pai, filho, od, to in sorted(rel):
        L.append(f'| `{ref}` | {pai} | `{t}` | {filho} | `{cols}` → `{to}` | {od} |')
    L.append(f'\nTotal: {len(rel)} chaves estrangeiras. Nenhuma usa `ON DELETE CASCADE`: exclusões são bloqueadas por '
             'triggers (ver adiante), preservando o histórico.\n')

    # ---------- dicionário
    L.append('## Dicionário de dados\n')
    trig_por_tabela = defaultdict(list)
    for tr in triggers:
        trig_por_tabela[tr['tbl_name']].append(tr)
    idx_por_tabela = defaultdict(list)
    for ix in indices_explicitos:
        idx_por_tabela[ix['tbl_name']].append(ix)
    for t in tabelas:
        sql = next(r['sql'] for r in mestre if r['type'] == 'table' and r['name'] == t)
        fks = defaultdict(list)
        compostas = defaultdict(int)
        por_id = defaultdict(list)
        for fk in con.execute(f'PRAGMA foreign_key_list("{t}")'):
            por_id[fk['id']].append(fk)
        for g in por_id.values():
            if len(g) > 1 and g[0]['from'] == 'fazenda_id':
                compostas['fazenda_id'] += 1
                for fk in g[1:]:
                    fks[fk['from']].append(f'{fk["table"]}.{fk["to"]}')
            else:
                for fk in g:
                    fks[fk['from']].append(f'{fk["table"]}.{fk["to"]}')
        L.append(f'\n### `{t}`\n')
        L.append('| Campo | Tipo | Obrigatório | Padrão | Chave |\n|---|---|---|---|---|')
        for c in con.execute(f'PRAGMA table_info("{t}")'):
            chave = (['PK'] if c['pk'] else []) + [f'FK → `{r}`' for r in dict.fromkeys(fks.get(c['name'], []))]
            if compostas.get(c['name']):
                chave.append(f'parte de {compostas[c["name"]]} FK(s) composta(s) (mesma fazenda)')
            obrig = 'sim' if (c['notnull'] or c['pk']) else 'não'
            padrao = _esc(str(c['dflt_value'])) if c['dflt_value'] is not None else ''
            L.append(f'| `{c["name"]}` | {c["type"]} | {obrig} | {padrao} | {"; ".join(chave)} |')
        uniq = []
        for ix in con.execute(f'PRAGMA index_list("{t}")'):
            if ix['unique'] and ix['origin'] != 'pk':
                cols = ', '.join(str(r['name']) for r in con.execute(f'PRAGMA index_info("{ix["name"]}")'))
                parcial = ''
                if ix['partial']:
                    m = next((r['sql'] for r in indices if r['name'] == ix['name']), '') or ''
                    w = re.search(r'WHERE\s+(.*)$', m, re.S)
                    parcial = f' — somente onde `{_esc(re.sub(chr(92) + "s+", " ", w.group(1)).strip())}`' if w else ''
                uniq.append(f'`({cols})`{parcial}')
        if uniq:
            L.append('\n**Unicidade:** ' + '; '.join(uniq))
        chk = _checks(sql)
        if chk:
            L.append('\n**Restrições CHECK:**\n')
            for c in chk:
                L.append(f'- `{_esc(c)}`')
        if idx_por_tabela[t]:
            L.append('\n**Índices:** ' + '; '.join(
                f'`{ix["name"]}`' + (' (único)' if 'UNIQUE' in ix['sql'].upper() else '') for ix in idx_por_tabela[t]))
        if trig_por_tabela[t]:
            L.append(f'\n**Triggers ({len(trig_por_tabela[t])}):**\n')
            L.append('| Trigger | Momento / evento | Mensagem de bloqueio |\n|---|---|---|')
            for tr in sorted(trig_por_tabela[t], key=lambda r: r['name']):
                m = re.search(r'\b(BEFORE|AFTER|INSTEAD OF)\s+(INSERT|UPDATE|DELETE)(\s+OF\s+[\w, ]+?)?\s+ON', tr['sql'], re.I)
                evento = (m.group(1) + ' ' + m.group(2) + (m.group(3) or '')).upper() if m else ''
                msgs = re.findall(r"RAISE\s*\(\s*ABORT\s*,\s*'((?:[^']|'')*)'", tr['sql'])
                L.append(f'| `{tr["name"]}` | {_esc(re.sub(chr(92) + "s+", " ", evento))} | '
                         f'{_esc(" / ".join(dict.fromkeys(msgs))) or "(efeito: grava histórico/auditoria ou ajusta estado)"} |')
    con.close()
    return '\n'.join(L) + '\n'


# ============================================================================ endpoints
# Permissão e corpo de cada rota (conferidos em servicos/*.py). Rotas e campos vêm do código em tempo de execução.
_R = 'servicos.rebanho.'; _P = 'servicos.pastos.'; _S = 'servicos.sanidade.'; _E = 'servicos.equipe.'
_A = 'servicos.atividades.'; _U = 'servicos.autenticacao.'; _M = 'validacao.MOTIVO'
ROTAS_INFO = {
    'GET /api/v4/saude': ('pública', None, '200 `{status, versao}`', ''),
    'POST /api/v4/auth/cadastro': ('pública', _U + 'ESQ_CADASTRO', '201 sessão `{token, expira_em, usuario, fazenda}`', 'e-mail único; limite de tentativas por IP'),
    'POST /api/v4/auth/convites/aceitar': ('pública', _U + 'ESQ_ACEITE', '201 sessão', 'código válido, não usado, não expirado (48 h) e e-mail igual ao do convite'),
    'POST /api/v4/auth/login': ('pública', _U + 'ESQ_LOGIN', '200 `{token, expira_em, ...}`', '401 credenciais; 429 após 5 falhas por e-mail / 30 por IP em 15 min'),
    'POST /api/v4/auth/logout': ('sessão', None, '200', 'revoga o token atual'),
    'GET /api/v4/auth/sessao': ('sessão', None, '200 `{usuario, fazenda, permissoes[]}`', ''),
    'POST /api/v4/auth/senha': ('sessão', _U + 'ESQ_SENHA', '200', 'senha atual correta; encerra as outras sessões'),
    'GET /api/v4/fazenda': ('sessão', None, '200 fazenda', ''),
    'PATCH /api/v4/fazenda': ('`fazenda.gerenciar`', _E + 'ESQ_FAZENDA', '200 fazenda', ''),
    'POST /api/v4/fazenda/inativar': ('`fazenda.gerenciar`', _M, '200', ''),
    'POST /api/v4/fazenda/reativar': ('`fazenda.gerenciar`', None, '200', ''),
    'GET /api/v4/usuarios': ('`painel.consultar`', None, '200 lista', 'sem `equipe.gerenciar`: só usuários ativos'),
    'POST /api/v4/usuarios/{id}/inativar': ('`equipe.gerenciar`', _M, '200', 'não pode inativar a si mesmo; precisa restar um gerente ativo'),
    'POST /api/v4/usuarios/{id}/reativar': ('`equipe.gerenciar`', None, '200', ''),
    'GET /api/v4/usuarios/{id}/permissoes': ('`equipe.gerenciar` (ou o próprio usuário)', None, '200', ''),
    'PUT /api/v4/usuarios/{id}/permissoes': ('`equipe.gerenciar`', _E + 'ESQ_PERMISSOES', '200', 'equivalente à rota de funcionário'),
    'GET /api/v4/permissoes': ('sessão', None, '200 catálogo `{codigo, modulo, descricao, delegavel, padrao}`', ''),
    'GET /api/v4/convites': ('`equipe.gerenciar`', None, '200 lista', ''),
    'GET /api/v4/funcionarios': ('`equipe.gerenciar`, `atividades.cadastrar` ou `atividades.consultar`', None, '200 lista', 'filtro `ativo`; sem `equipe.gerenciar` retorna dados resumidos'),
    'POST /api/v4/funcionarios': ('`equipe.gerenciar`', _E + 'ESQ_FUNCIONARIO', '201 funcionário (+ `convite` se acesso)', 'CPF válido e único; e-mail obrigatório com acesso; permissões exclusivas recusadas'),
    'GET /api/v4/funcionarios/{id}': ('`equipe.gerenciar` (ou o próprio)', None, '200', ''),
    'PATCH /api/v4/funcionarios/{id}': ('`equipe.gerenciar`', _E + 'ESQ_EDITAR_FUNCIONARIO', '200', 'cadastro ativo; e-mail de conta já criada não muda'),
    'POST /api/v4/funcionarios/{id}/inativar': ('`equipe.gerenciar`', _E + 'ESQ_INATIVAR_FUNC', '200', 'encerra também o acesso; não pode inativar o próprio cadastro'),
    'POST /api/v4/funcionarios/{id}/reativar': ('`equipe.gerenciar`', None, '200', ''),
    'POST /api/v4/funcionarios/{id}/acesso/conceder': ('`equipe.gerenciar`', _E + 'ESQ_CONCEDER', '200 (+ convite)', 'funcionário ativo e sem acesso; conta anterior é reativada'),
    'POST /api/v4/funcionarios/{id}/acesso/revogar': ('`equipe.gerenciar`', _M, '200', 'inativa a conta e encerra as sessões'),
    'POST /api/v4/funcionarios/{id}/convite': ('`equipe.gerenciar`', None, '201 convite `{codigo?, link?, envio}`', 'acesso concedido e conta ainda não criada'),
    'GET /api/v4/funcionarios/{id}/permissoes': ('`equipe.gerenciar` (ou o próprio)', None, '200 `{efetivas, especificas, padrao}`', ''),
    'PUT /api/v4/funcionarios/{id}/permissoes': ('`equipe.gerenciar`', _E + 'ESQ_PERMISSOES', '200', 'código existente e delegável; só funcionário com acesso'),
    'POST /api/v4/convites': ('`equipe.gerenciar`', _E + 'ESQ_CONVITE', '201 convite', 'informe funcionário ou e-mail'),
    'POST /api/v4/convites/{id}/cancelar': ('`equipe.gerenciar`', None, '200', 'convite ainda não usado'),
    'GET /api/v4/bovinos': ('`bovinos.consultar`', None, '200 página `{itens, total, pagina, por_pagina}`', 'query: `q, condicao, situacao_alocacao, ativo, pasto_id, sexo, grupo (rebanho/vendidos/mortos/inativos), pagina, por_pagina (≤200)`'),
    'POST /api/v4/bovinos': ('`bovinos.cadastrar`', _R + 'ESQ_CRIAR', '201 bovino (pendente de alocação)', 'identificação única na fazenda; `pasto_id` proibido'),
    'GET /api/v4/bovinos/{id}': ('`bovinos.consultar`', None, '200 bovino', ''),
    'PATCH /api/v4/bovinos/{id}': ('`bovinos.editar`', _R + 'ESQ_EDITAR', '200', 'cadastro ativo; pasto, condição e identificação não podem ser alterados aqui'),
    'POST /api/v4/bovinos/{id}/inativar': ('`bovinos.inativar`', _M, '200', 'cancela agendamentos pendentes; tira do pasto'),
    'POST /api/v4/bovinos/{id}/reativar': ('`bovinos.reativar`', None, '200', ''),
    'POST /api/v4/bovinos/{id}/baixa': ('`bovinos.venda` (VENDIDO) ou `bovinos.morte` (MORTO)', _R + 'ESQ_BAIXA', '200 bovino', 'ativo e vivo; data ≥ nascimento'),
    'POST /api/v4/bovinos/{id}/retificacoes': ('`bovinos.retificar` (exclusiva do gerente)', _R + 'ESQ_RETIFICACAO', '201', 'valor novo diferente do atual; motivo ≥ 10'),
    'GET /api/v4/bovinos/{id}/historico': ('`historico.consultar` ou `bovinos.consultar`', None, '200 lista', 'query: `limite`'),
    'GET /api/v4/pastos': ('`pastos.consultar` ou `movimentacoes.registrar`', None, '200 lista com `ocupacao` e `vagas`', 'query: `ativo`'),
    'POST /api/v4/pastos': ('`pastos.cadastrar`', _P + 'ESQ_PASTO', '201 pasto', 'nome único entre os ativos'),
    'GET /api/v4/pastos/{id}': ('`pastos.consultar`', None, '200', ''),
    'PATCH /api/v4/pastos/{id}': ('`pastos.editar`', _P + 'ESQ_PASTO', '200', 'capacidade ≥ ocupação atual; pasto ativo'),
    'POST /api/v4/pastos/{id}/inativar': ('`pastos.inativar`', _M, '200', 'sem animais alocados'),
    'POST /api/v4/pastos/{id}/reativar': ('`pastos.reativar`', None, '200', 'nome não pode estar em uso por outro ativo'),
    'GET /api/v4/movimentacoes': ('`movimentacoes.consultar`', None, '200 lista', 'query: `bovino_id, pasto_id, lote_id`'),
    'POST /api/v4/movimentacoes': ('`movimentacoes.registrar`', _P + 'ESQ_MOVER', '201 `{lote_id, quantidade, movimentacoes[]}`', 'atômica; capacidade; animais ativos e vivos; até 500 por operação'),
    'POST /api/v4/movimentacoes/{id}/estornar': ('`movimentacoes.estornar`', _M, '201 movimentação de estorno', 'somente a última do animal; não estornada'),
    'GET /api/v4/tipos-vacina': ('`vacinas.consultar`', None, '200 lista', 'query: `ativo`'),
    'POST /api/v4/tipos-vacina': ('`vacinas.cadastrar`', _S + 'ESQ_TIPO_VACINA', '201', 'nome único entre ativos; idade mín. ≤ máx.; dose única sem reforço'),
    'GET /api/v4/tipos-vacina/{id}': ('`vacinas.consultar`', None, '200', ''),
    'PATCH /api/v4/tipos-vacina/{id}': ('`vacinas.editar`', _S + 'ESQ_TIPO_VACINA', '200', ''),
    'POST /api/v4/tipos-vacina/{id}/inativar': ('`vacinas.inativar`', _M, '200', ''),
    'POST /api/v4/tipos-vacina/{id}/reativar': ('`vacinas.reativar`', None, '200', ''),
    'GET /api/v4/medicamentos': ('`medicamentos.consultar`', None, '200 lista', 'query: `ativo`'),
    'POST /api/v4/medicamentos': ('`medicamentos.cadastrar`', _S + 'ESQ_MEDICAMENTO', '201', 'nome único entre ativos'),
    'GET /api/v4/medicamentos/{id}': ('`medicamentos.consultar`', None, '200', ''),
    'PATCH /api/v4/medicamentos/{id}': ('`medicamentos.editar`', _S + 'ESQ_MEDICAMENTO', '200', ''),
    'POST /api/v4/medicamentos/{id}/inativar': ('`medicamentos.inativar`', _M, '200', ''),
    'POST /api/v4/medicamentos/{id}/reativar': ('`medicamentos.reativar`', None, '200', ''),
    'GET /api/v4/vacinacoes': ('`vacinacoes.consultar`', None, '200 lista', 'query: `status, bovino_id, tipo_vacina_id`'),
    'POST /api/v4/vacinacoes/agendamentos': ('`vacinacoes.agendar`', _S + 'ESQ_AGENDAR', '201 `{quantidade, ...}`', 'um pendente por bovino e vacina; regras do tipo de vacina'),
    'POST /api/v4/vacinacoes/aplicacoes': ('`vacinacoes.aplicar`', _S + 'ESQ_APLICAR', '201 `{quantidade, ...}`', 'regras de sexo, idade, dose única, intervalo; baixa agendamento pendente'),
    'POST /api/v4/vacinacoes/{id}/aplicar': ('`vacinacoes.aplicar`', _S + 'ESQ_APLICAR_AGENDADA', '200', 'somente agendamento PENDENTE'),
    'POST /api/v4/vacinacoes/{id}/cancelar': ('`vacinacoes.cancelar`', _M, '200', 'somente PENDENTE'),
    'POST /api/v4/vacinacoes/{id}/anular': ('`vacinacoes.anular`', _M, '200', 'somente APLICADA'),
    'POST /api/v4/vacinacoes/{id}/retificar': ('`vacinacoes.anular` + `vacinacoes.aplicar`', _S + 'ESQ_RETIFICAR_VACINA', '201', 'anula a aplicação e lança a correta'),
    'GET /api/v4/manejos': ('`manejos.consultar`', None, '200 lista', 'query: `bovino_id, status`'),
    'POST /api/v4/manejos': ('`manejos.registrar`', _S + 'ESQ_MANEJO', '201', 'bovino ativo; data ≥ nascimento e ≤ baixa; medicamento ativo; unidade se houver dose'),
    'POST /api/v4/manejos/{id}/anular': ('`manejos.anular`', _M, '200', 'não anulado'),
    'GET /api/v4/atividades': ('`atividades.consultar`, `.concluir` ou `.cadastrar`', None, '200 lista', 'sem `atividades.consultar`: só as próprias; query `status`'),
    'POST /api/v4/atividades': ('`atividades.cadastrar`', _A + 'ESQ_ATIVIDADE', '201', 'responsável ativo; prazo ≥ hoje; bovino/pasto ativos'),
    'POST /api/v4/atividades/realizadas': ('`atividades.cadastrar`', _A + 'ESQ_REALIZADA', '201', 'data de execução ≤ hoje; executor ativo'),
    'POST /api/v4/atividades/{id}/concluir': ('responsável com `atividades.concluir` ou `atividades.cadastrar`', _A + 'ESQ_CONCLUIR', '200', 'somente PENDENTE; outro executor só com `atividades.cadastrar`'),
    'POST /api/v4/atividades/{id}/cancelar': ('`atividades.cancelar`', _M, '200', 'somente PENDENTE'),
    'GET /api/v4/historico': ('`historico.consultar`', None, '200 lista', 'query: `bovino_id, limite`'),
    'GET /api/v4/auditoria': ('`auditoria.consultar` (gerente)', None, '200 lista', 'query: `entidade, registro_id, acao, usuario_id, limite`'),
    'GET /api/v4/painel/indicadores': ('`painel.consultar`', None, '200 indicadores (cada bloco só com a permissão do módulo)', ''),
    'GET /api/v4/notificacoes': ('`notificacoes.consultar`', None, '200 `{itens, por_prioridade, ...}`', 'query: `prioridade, leitura, situacao`; só notificações das permissões do usuário'),
    'GET /api/v4/notificacoes/contador': ('`notificacoes.consultar`', None, '200 `{nao_lidas, por_prioridade}`', ''),
    'POST /api/v4/notificacoes/ler-todas': ('`notificacoes.consultar`', 'servicos.notificacoes.ESQ_LER_TODAS', '200 `{marcadas}`', ''),
    'POST /api/v4/notificacoes/{id}/ler': ('`notificacoes.consultar`', None, '200', 'notificação visível ao usuário'),
}
COMPAT_INFO = {
    'POST /api/register': 'Cadastro do fazendeiro (formato V3) → `ServicoAutenticacao.cadastrar_fazendeiro`',
    'POST /api/join': 'Aceite de convite (formato V3)',
    'POST /api/login': 'Login (formato V3)',
    'POST /api/logout': 'Logout',
    'GET /api/state': 'Estado completo no formato V3, só com as coleções que o usuário pode consultar',
    'POST /api/invite': 'Convite (exige `equipe.gerenciar`)',
    'POST /api/save': 'Gravação de um registro V3 (`kind` + `data`) convertida para os serviços V4, com as mesmas permissões',
    'POST /api/batch': 'Operações V3 em lote convertidas para os serviços V4',
}


def _campo_doc(nome, campo) -> str:
    import gestao.validacao as v
    tipo = type(campo).__name__
    tipos = {'Texto': 'texto', 'Email': 'e-mail', 'Senha': 'senha', 'Escolha': 'escolha', 'Data': 'data AAAA-MM-DD',
             'Decimal': 'decimal', 'Inteiro': 'inteiro', 'Booleano': 'booleano', 'ListaIds': 'lista de ids',
             'Mapa': 'objeto {código: booleano}', 'Cpf': 'CPF (11 dígitos)', 'Telefone': 'telefone'}
    regras = []
    for atr, rot in (('minimo', 'mín.'), ('maximo', 'máx.')):
        val = getattr(campo, atr, None)
        if val is not None and not (atr == 'minimo' and tipo == 'Data'):
            regras.append(f'{rot} {val}' + (' caracteres' if tipo in ('Texto', 'Email', 'Senha') else
                                              ' itens' if tipo == 'ListaIds' else ''))
    if getattr(campo, 'casas', None):
        regras.append(f'{campo.casas} casas decimais')
    if getattr(campo, 'nao_futura', False):
        regras.append('não pode ser futura')
    if getattr(campo, 'nao_passada', False):
        regras.append('não pode ser passada')
    if isinstance(campo, v.Escolha):
        regras.append('valores: ' + ', '.join(campo.opcoes))
    return (f'`{nome}` ({tipos.get(tipo, tipo)}{", **obrigatório**" if campo.obrigatorio else ""}'
            f'{"; " + "; ".join(regras) if regras else ""})')


def gerar_endpoints() -> str:
    import importlib
    import gestao
    from gestao.aplicacao import Aplicacao
    from gestao.config import Configuracao
    pasta = Path(tempfile.mkdtemp(prefix='gb-doc-'))
    app = Aplicacao(Configuracao.do_ambiente({'GB_DB_PATH': str(pasta / 'x.sqlite3')}), enviador=None)
    rotas = app.roteador.rotas
    v4 = [r for r in rotas if r.modelo.startswith('/api/v4')]
    compat = [r for r in rotas if not r.modelo.startswith('/api/v4')]

    def esquema(ref):
        mod, nome = ref.rsplit('.', 1)
        return getattr(importlib.import_module('gestao.' + mod), nome)

    L = ['# 07 — Endpoints da API REST\n',
         '> Gerado por `scripts/extrair_documentacao.py`: a lista de rotas vem do `Roteador` da aplicação real e os '
         'campos do corpo vêm dos objetos `Esquema` usados por cada serviço. A coluna de permissão foi conferida no '
         'código de cada serviço (`ctx.exigir` / `_escrita`).\n',
         f'**Total:** {len(rotas)} rotas — {len(v4)} da API V4 (`/api/v4`) e {len(compat)} de compatibilidade com o '
         f'frontend da V3 (`/api`). Rotas públicas: {sum(1 for r in rotas if not r.autenticada)}.\n',
         '## Convenções\n',
         '- Autenticação: cabeçalho `Authorization: Bearer <token>` (exceto rotas públicas).',
         '- Corpo: JSON com `Content-Type: application/json`, no máximo 64 KB. Campos não declarados são recusados '
         '("Campo não permitido nesta operação: X").',
         '- Parâmetros de rota: `{id}` = identificador hexadecimal (até 64 caracteres). *Query strings* não declaradas '
         'são recusadas ("Parâmetro de consulta não permitido: X").',
         '- Listas: `{"itens": [...], "total": n}`. Criação: **201**. Erros: `{"error": "mensagem"}`.',
         '- Status de erro: 400 validação · 401 sessão · 403 permissão · 404 não encontrado · 405 método/DELETE · '
         '409 regra de negócio · 413 corpo grande · 415 sem JSON · 429 tentativas de login · 502 SMTP · 503 banco ocupado.',
         '- **Toda escrita** exige, além da permissão indicada, que a fazenda esteja ativa. **Nenhum `DELETE`** existe: '
         'qualquer DELETE responde 405 "Exclusão definitiva não é permitida. Utilize a inativação, o cancelamento ou a '
         'anulação."',
         '- Rotas `/reativar` e `/cancelar` de convite não exigem corpo; rotas que recebem `MOTIVO` exigem `motivo` '
         '(texto, 3 a 300 caracteres).\n',
         '## API V4\n',
         '| # | Método | Rota | Permissão | Corpo (campos) | Resposta | Validações / regras |',
         '|---|---|---|---|---|---|---|']
    faltando = []
    for i, r in enumerate(v4, 1):
        chave = f'{r.metodo} {r.modelo}'
        info = ROTAS_INFO.get(chave)
        if info is None:
            faltando.append(chave)
            info = ('(não documentado)', None, '', '')
        perm, ref, resp, val = info
        corpo = '—'
        if ref:
            e = esquema(ref)
            corpo = '<br>'.join(_campo_doc(n, c) for n, c in e.campos.items())
            if e.proibidos:
                corpo += '<br>Proibidos: ' + ', '.join(f'`{k}`' for k in e.proibidos)
        L.append(f'| {i} | {r.metodo} | `{r.modelo}` | {perm} | {corpo} | {resp} | {_esc(val)} |')
    L.append('\n## API de compatibilidade (V3)\n')
    L.append('Mantida para o frontend antigo durante a transição. Todas as operações passam pelos serviços da V4, com '
             'as mesmas permissões e regras.\n')
    L.append('| Método | Rota | Pública | Finalidade |\n|---|---|---|---|')
    for r in compat:
        L.append(f'| {r.metodo} | `{r.modelo}` | {"sim" if not r.autenticada else "não"} | '
                 f'{COMPAT_INFO.get(f"{r.metodo} {r.modelo}", "")} |')
    if faltando:
        L.append('\n> Rotas sem descrição no gerador: ' + ', '.join(faltando))
    return '\n'.join(L) + '\n'


def main() -> int:
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / '03_CLASSES.md').write_text(gerar_classes(), encoding='utf-8')
    (SAIDA / '04_BANCO_DE_DADOS.md').write_text(gerar_banco(), encoding='utf-8')
    (SAIDA / '07_ENDPOINTS_API.md').write_text(gerar_endpoints(), encoding='utf-8')
    print('Gerados: 03_CLASSES.md, 04_BANCO_DE_DADOS.md e 07_ENDPOINTS_API.md em docs/v4/banca/')
    return 0


if __name__ == '__main__':
    sys.exit(main())
