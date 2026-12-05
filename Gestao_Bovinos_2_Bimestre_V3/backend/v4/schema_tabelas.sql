-- =====================================================================
-- Gestão de Bovinos V4 — modelagem relacional (SQLite >= 3.37)
-- Revisão da Etapa 2: permissões por funcionário, regras de vacinação
-- (dose única, intervalo mínimo), data da movimentação e índices de login.
-- Revisão da Etapa 3: cadastro de FUNCIONÁRIO separado da CONTA de usuário
-- (acesso ao sistema opcional), permissões por módulo atribuídas ao
-- funcionário, executor x registrador das atividades e central de notificações.
-- Parte 1/2: tabelas, chaves e índices.
-- Parte 2/2 (schema_regras.sql): triggers de integridade, auditoria e
-- proibição de exclusão definitiva.
--
-- Convenções
--   * id ............ TEXT. Novos registros: UUID v4 em hex (32 caracteres).
--                     Registros migrados da V3 preservam o id original
--                     sempre que ele já era um identificador técnico.
--   * datas ......... TEXT 'AAAA-MM-DD' (validada com date()).
--   * instantes ..... TEXT ISO-8601 UTC 'AAAA-MM-DDTHH:MM:SSZ'.
--   * booleanos ..... INTEGER 0/1.
--   * fonte ......... 'SISTEMA' (criado pela aplicação) ou 'MIGRACAO_V3'.
--   * Isolamento .... toda tabela operacional possui fazenda_id e as chaves
--                     estrangeiras são COMPOSTAS (fazenda_id, id). Assim o
--                     próprio banco impede que um registro de uma fazenda
--                     aponte para registro de outra.
--   * Exclusão ...... proibida por trigger (ver schema_regras.sql).
--                     Cadastros usam ativo/inativado_em/motivo_inativacao;
--                     eventos usam cancelamento, anulação ou estorno.
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- Controle de versão do schema
-- ---------------------------------------------------------------------
CREATE TABLE schema_versao (
  versao        INTEGER PRIMARY KEY,
  descricao     TEXT NOT NULL,
  aplicada_em   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
) STRICT;

-- ---------------------------------------------------------------------
-- Fazendas (propriedades) — unidade de isolamento dos dados
-- ---------------------------------------------------------------------
CREATE TABLE fazendas (
  id                 TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  nome               TEXT NOT NULL CHECK (length(trim(nome)) > 0),
  ativo              INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em       TEXT,
  inativado_por      TEXT REFERENCES usuarios(id),
  motivo_inativacao  TEXT,
  fonte              TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_em      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por     TEXT REFERENCES usuarios(id),
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;

-- ---------------------------------------------------------------------
-- Perfis e permissões (RBAC simples, dados de referência globais)
-- ---------------------------------------------------------------------
CREATE TABLE perfis (
  codigo     TEXT PRIMARY KEY CHECK (codigo IN ('gerente','funcionario')),
  nome       TEXT NOT NULL
) STRICT;

CREATE TABLE permissoes (
  codigo     TEXT PRIMARY KEY CHECK (codigo GLOB '[a-z]*.[a-z]*'),
  modulo     TEXT NOT NULL,     -- agrupamento exibido na tela de permissões
  ordem      INTEGER NOT NULL,  -- ordem de exibição
  descricao  TEXT NOT NULL,
  -- 0 = exclusiva do gerente (não pode ser concedida a funcionário)
  delegavel  INTEGER NOT NULL DEFAULT 1 CHECK (delegavel IN (0,1))
) STRICT;

CREATE TABLE perfil_permissoes (
  perfil     TEXT NOT NULL REFERENCES perfis(codigo),
  permissao  TEXT NOT NULL REFERENCES permissoes(codigo),
  PRIMARY KEY (perfil, permissao)
) STRICT, WITHOUT ROWID;

-- ---------------------------------------------------------------------
-- Usuários (um usuário pertence a uma fazenda, como na V3)
-- ---------------------------------------------------------------------
CREATE TABLE usuarios (
  id                 TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  fazenda_id         TEXT NOT NULL REFERENCES fazendas(id),
  email              TEXT NOT NULL COLLATE NOCASE UNIQUE
                       CHECK (email = lower(trim(email)) AND email LIKE '%_@_%'),
  nome               TEXT NOT NULL CHECK (length(trim(nome)) > 0),
  senha_hash         TEXT NOT NULL CHECK (instr(senha_hash, ':') > 0),  -- salt:pbkdf2 (formato V3)
  perfil             TEXT NOT NULL REFERENCES perfis(codigo),
  ultimo_login_em    TEXT,
  ativo              INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em       TEXT,
  inativado_por      TEXT,
  motivo_inativacao  TEXT,
  fonte              TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por         TEXT,
  atualizado_em      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por     TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, inativado_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;
CREATE INDEX ix_usuarios_fazenda ON usuarios(fazenda_id, ativo);

-- ---------------------------------------------------------------------
-- Funcionários (Etapa 3): cadastro de quem trabalha na propriedade,
-- SEPARADO da conta de acesso. Um diarista pode existir sem e-mail, sem
-- senha e sem login, e mesmo assim receber e executar atividades.
--   acesso_sistema = 0 ... sem login (usuario_id pode apontar para uma conta
--                          antiga, que fica inativa)
--   acesso_sistema = 1 ... e-mail obrigatório; a conta é criada pelo aceite
--                          do convite e vinculada em usuario_id
-- O fazendeiro (gerente) também tem um cadastro de funcionário.
-- ---------------------------------------------------------------------
CREATE TABLE funcionarios (
  id                 TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  fazenda_id         TEXT NOT NULL REFERENCES fazendas(id),
  nome               TEXT NOT NULL CHECK (length(trim(nome)) > 0),
  funcao             TEXT NOT NULL CHECK (length(trim(funcao)) > 0),
  tipo_vinculo       TEXT NOT NULL CHECK (tipo_vinculo IN
                       ('Proprietário','CLT','Diarista','Temporário','Terceirizado','Familiar','Outro')),
  telefone           TEXT CHECK (telefone IS NULL OR (length(telefone) BETWEEN 8 AND 20)),
  cpf                TEXT CHECK (cpf IS NULL OR (length(cpf) = 11 AND cpf NOT GLOB '*[^0-9]*')),
  email              TEXT COLLATE NOCASE CHECK (email IS NULL OR (email = lower(trim(email)) AND email LIKE '%_@_%')),
  data_inicio        TEXT NOT NULL CHECK (date(data_inicio) IS data_inicio),
  data_encerramento  TEXT CHECK (data_encerramento IS NULL OR date(data_encerramento) IS data_encerramento),
  observacoes        TEXT,
  acesso_sistema     INTEGER NOT NULL DEFAULT 0 CHECK (acesso_sistema IN (0,1)),
  usuario_id         TEXT UNIQUE,
  ativo              INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em       TEXT,
  inativado_por      TEXT,
  motivo_inativacao  TEXT,
  fonte              TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por         TEXT,
  atualizado_em      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por     TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, usuario_id)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, inativado_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK (data_encerramento IS NULL OR data_encerramento >= data_inicio),
  CHECK (acesso_sistema = 0 OR email IS NOT NULL),          -- acesso exige e-mail
  CHECK (ativo = 1 OR acesso_sistema = 0),                  -- funcionário inativo não acessa
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;
CREATE INDEX ix_funcionarios_fazenda ON funcionarios(fazenda_id, ativo, nome);
CREATE UNIQUE INDEX ux_funcionarios_cpf ON funcionarios(fazenda_id, cpf) WHERE cpf IS NOT NULL;

-- ---------------------------------------------------------------------
-- Permissões específicas por funcionário (sobrepõem o padrão do perfil).
--   concedida = 1 ... permissão concedida além do padrão
--   concedida = 0 ... permissão retirada do padrão
-- Pertencem ao FUNCIONÁRIO (podem ser definidas antes do aceite do convite).
-- Alterações são registradas na auditoria; a linha nunca é apagada.
-- ---------------------------------------------------------------------
CREATE TABLE funcionario_permissoes (
  fazenda_id      TEXT NOT NULL REFERENCES fazendas(id),
  funcionario_id  TEXT NOT NULL,
  permissao       TEXT NOT NULL REFERENCES permissoes(codigo),
  concedida       INTEGER NOT NULL CHECK (concedida IN (0,1)),
  atualizado_em   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por  TEXT NOT NULL,
  PRIMARY KEY (funcionario_id, permissao),
  FOREIGN KEY (fazenda_id, funcionario_id) REFERENCES funcionarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id)
) STRICT, WITHOUT ROWID;

-- ---------------------------------------------------------------------
-- Sessões (dado técnico; revogação em vez de exclusão)
-- ---------------------------------------------------------------------
CREATE TABLE sessoes (
  token_hash         TEXT PRIMARY KEY CHECK (length(token_hash) = 64),   -- sha256 hex
  usuario_id         TEXT NOT NULL REFERENCES usuarios(id),
  criada_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  expira_em          TEXT NOT NULL,
  revogada_em        TEXT,
  motivo_revogacao   TEXT CHECK (motivo_revogacao IN
                       ('LOGOUT','USUARIO_INATIVADO','SENHA_ALTERADA','ADMINISTRATIVO','PERMISSOES_ALTERADAS')),
  CHECK ((revogada_em IS NULL) = (motivo_revogacao IS NULL))
) STRICT, WITHOUT ROWID;
CREATE INDEX ix_sessoes_usuario ON sessoes(usuario_id);
CREATE INDEX ix_sessoes_expira  ON sessoes(expira_em);

-- ---------------------------------------------------------------------
-- Convites (uso único; marcados como usados/cancelados, nunca apagados)
-- ---------------------------------------------------------------------
CREATE TABLE convites (
  id                 TEXT PRIMARY KEY,
  fazenda_id         TEXT NOT NULL REFERENCES fazendas(id),
  codigo_hash        TEXT NOT NULL UNIQUE CHECK (length(codigo_hash) = 64),
  email              TEXT NOT NULL COLLATE NOCASE CHECK (email LIKE '%_@_%'),
  perfil             TEXT NOT NULL DEFAULT 'funcionario' REFERENCES perfis(codigo),
  funcionario_id     TEXT,   -- cadastro que receberá a conta (Etapa 3)
  criado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por         TEXT,
  expira_em          TEXT NOT NULL,
  usado_em           TEXT,
  usado_por          TEXT,
  cancelado_em       TEXT,
  cancelado_por      TEXT,
  fonte              TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  FOREIGN KEY (fazenda_id, criado_por)    REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, usado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, cancelado_por) REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, funcionario_id) REFERENCES funcionarios(fazenda_id, id),
  CHECK (funcionario_id IS NOT NULL OR fonte = 'MIGRACAO_V3'),
  CHECK (NOT (usado_em IS NOT NULL AND cancelado_em IS NOT NULL))
) STRICT;
CREATE INDEX ix_convites_email ON convites(email);
CREATE INDEX ix_convites_fazenda ON convites(fazenda_id);

-- ---------------------------------------------------------------------
-- Pastos
-- ---------------------------------------------------------------------
CREATE TABLE pastos (
  id                 TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  fazenda_id         TEXT NOT NULL REFERENCES fazendas(id),
  nome               TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(nome)) > 0),
  tipo               TEXT CHECK (tipo IN ('Próprio','Alugado')),
  capacidade         INTEGER NOT NULL CHECK (capacidade > 0),
  area_ha            REAL CHECK (area_ha IS NULL OR area_ha > 0),
  observacoes        TEXT,
  ativo              INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em       TEXT,
  inativado_por      TEXT,
  motivo_inativacao  TEXT,
  fonte              TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por         TEXT,
  atualizado_em      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por     TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, inativado_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;
-- Nome único apenas entre pastos ATIVOS (um pasto inativo pode ser reativado;
-- duplicados históricos da V3 são migrados como inativos).
CREATE UNIQUE INDEX ux_pastos_nome_ativo ON pastos(fazenda_id, nome) WHERE ativo = 1;

-- ---------------------------------------------------------------------
-- Bovinos
--   Três dimensões independentes de estado:
--     ativo .............. situação CADASTRAL (1 = cadastro válido;
--                          0 = cadastro inativado, ex.: lançado por engano)
--     condicao ........... condição do ANIMAL: VIVO | VENDIDO | MORTO
--     situacao_alocacao .. derivada (coluna gerada): ALOCADO | PENDENTE |
--                          NAO_SE_APLICA (vendido, morto ou inativo)
--   pasto_id só é alterado por movimentações (trigger).
-- ---------------------------------------------------------------------
CREATE TABLE bovinos (
  id                 TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  fazenda_id         TEXT NOT NULL REFERENCES fazendas(id),
  identificacao      TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(identificacao)) > 0), -- brinco/código visível
  marca              TEXT,
  sexo               TEXT CHECK (sexo IN ('Fêmea','Macho')),
  raca               TEXT,
  data_nascimento    TEXT CHECK (data_nascimento IS NULL OR date(data_nascimento) IS data_nascimento),
  peso_kg            REAL CHECK (peso_kg IS NULL OR peso_kg > 0),
  pasto_id           TEXT,
  condicao           TEXT NOT NULL DEFAULT 'VIVO' CHECK (condicao IN ('VIVO','VENDIDO','MORTO')),
  data_baixa         TEXT CHECK (data_baixa IS NULL OR date(data_baixa) IS data_baixa),
  motivo_baixa       TEXT,
  situacao_alocacao  TEXT GENERATED ALWAYS AS (
                       CASE WHEN pasto_id IS NOT NULL THEN 'ALOCADO'
                            WHEN ativo = 1 AND condicao = 'VIVO' THEN 'PENDENTE'
                            ELSE 'NAO_SE_APLICA' END) VIRTUAL,
  ativo              INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em       TEXT,
  inativado_por      TEXT,
  motivo_inativacao  TEXT,
  fonte              TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por         TEXT,
  atualizado_em      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por     TEXT,
  UNIQUE (fazenda_id, id),
  UNIQUE (fazenda_id, identificacao),
  FOREIGN KEY (fazenda_id, pasto_id)       REFERENCES pastos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, inativado_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  -- Só animal vivo e com cadastro ativo ocupa pasto.
  CHECK (pasto_id IS NULL OR (ativo = 1 AND condicao = 'VIVO')),
  -- Baixa (venda/morte) exige data, exceto registros legados sem essa informação.
  CHECK ((condicao = 'VIVO' AND data_baixa IS NULL AND motivo_baixa IS NULL)
      OR (condicao <> 'VIVO' AND (data_baixa IS NOT NULL OR fonte = 'MIGRACAO_V3'))),
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;
CREATE INDEX ix_bovinos_pasto    ON bovinos(fazenda_id, pasto_id) WHERE pasto_id IS NOT NULL;
CREATE INDEX ix_bovinos_situacao ON bovinos(fazenda_id, ativo, condicao);

-- ---------------------------------------------------------------------
-- Movimentações de pasto (imutáveis; correção por ESTORNO)
--   ALOCACAO ...... sem pasto -> pasto (a primeira é registrada como
--                   PRIMEIRA_ALOCACAO no histórico)
--   TRANSFERENCIA . pasto -> pasto
--   SAIDA ......... pasto -> sem pasto (antes de venda, morte ou inativação)
--   ESTORNO ....... desfaz a última movimentação do animal
--   MIGRACAO ...... posição herdada da V3
-- ---------------------------------------------------------------------
CREATE TABLE movimentacoes (
  id                         TEXT PRIMARY KEY,
  fazenda_id                 TEXT NOT NULL REFERENCES fazendas(id),
  bovino_id                  TEXT NOT NULL,
  tipo                       TEXT NOT NULL CHECK (tipo IN ('ALOCACAO','TRANSFERENCIA','SAIDA','ESTORNO','MIGRACAO')),
  pasto_origem_id            TEXT,
  pasto_destino_id           TEXT,
  lote_id                    TEXT,             -- agrupa movimentações feitas em lote
  motivo                     TEXT,
  movimentacao_estornada_id  TEXT UNIQUE,
  -- data do manejo no campo (informada pelo usuário); ocorrido_em = instante do registro
  data_movimentacao          TEXT DEFAULT (date('now','-3 hours'))
                             CHECK (data_movimentacao IS NULL OR date(data_movimentacao) IS data_movimentacao),
  ocorrido_em                TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  registrado_por             TEXT,
  fonte                      TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, bovino_id)                 REFERENCES bovinos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, pasto_origem_id)           REFERENCES pastos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, pasto_destino_id)          REFERENCES pastos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, movimentacao_estornada_id) REFERENCES movimentacoes(fazenda_id, id),
  FOREIGN KEY (fazenda_id, registrado_por)            REFERENCES usuarios(fazenda_id, id),
  CHECK (pasto_origem_id IS NOT pasto_destino_id),
  CHECK (tipo <> 'ALOCACAO'      OR (pasto_origem_id IS NULL AND pasto_destino_id IS NOT NULL)),
  CHECK (tipo <> 'TRANSFERENCIA' OR (pasto_origem_id IS NOT NULL AND pasto_destino_id IS NOT NULL)),
  CHECK (tipo <> 'SAIDA'         OR (pasto_origem_id IS NOT NULL AND pasto_destino_id IS NULL)),
  CHECK ((tipo = 'ESTORNO') = (movimentacao_estornada_id IS NOT NULL)),
  CHECK (tipo <> 'ESTORNO' OR coalesce(length(trim(motivo)), 0) > 0),
  CHECK ((tipo = 'MIGRACAO') = (fonte = 'MIGRACAO_V3')),
  CHECK (registrado_por IS NOT NULL OR fonte = 'MIGRACAO_V3'),
  CHECK (data_movimentacao IS NOT NULL OR fonte = 'MIGRACAO_V3')
) STRICT;
CREATE INDEX ix_mov_bovino  ON movimentacoes(bovino_id, ocorrido_em);
CREATE INDEX ix_mov_destino ON movimentacoes(fazenda_id, pasto_destino_id);
CREATE INDEX ix_mov_origem  ON movimentacoes(fazenda_id, pasto_origem_id);
CREATE INDEX ix_mov_lote    ON movimentacoes(lote_id) WHERE lote_id IS NOT NULL;

-- ---------------------------------------------------------------------
-- Tipos de vacina
-- ---------------------------------------------------------------------
CREATE TABLE tipos_vacina (
  id                     TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  fazenda_id             TEXT NOT NULL REFERENCES fazendas(id),
  nome                   TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(nome)) > 0),
  sexo_indicado          TEXT CHECK (sexo_indicado IN ('Fêmea','Macho','Ambos')),
  idade_indicada         TEXT,              -- texto livre herdado da V3
  idade_minima_meses     INTEGER CHECK (idade_minima_meses IS NULL OR idade_minima_meses >= 0),
  idade_maxima_meses     INTEGER CHECK (idade_maxima_meses IS NULL OR idade_maxima_meses >= 0),
  intervalo_reforco_dias INTEGER CHECK (intervalo_reforco_dias IS NULL OR intervalo_reforco_dias > 0), -- periodicidade
  intervalo_minimo_dias  INTEGER CHECK (intervalo_minimo_dias IS NULL OR intervalo_minimo_dias > 0),   -- entre doses
  dose_unica             INTEGER NOT NULL DEFAULT 0 CHECK (dose_unica IN (0,1)),
  observacoes            TEXT,
  ativo                  INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em           TEXT,
  inativado_por          TEXT,
  motivo_inativacao      TEXT,
  fonte                  TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por             TEXT,
  atualizado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por         TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, inativado_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK (idade_minima_meses IS NULL OR idade_maxima_meses IS NULL OR idade_minima_meses <= idade_maxima_meses),
  CHECK (dose_unica = 0 OR intervalo_reforco_dias IS NULL),
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;
CREATE UNIQUE INDEX ux_tipos_vacina_nome_ativo ON tipos_vacina(fazenda_id, nome) WHERE ativo = 1;

-- ---------------------------------------------------------------------
-- Vacinações (agendamento + aplicação; cancelamento/anulação auditados)
--   PENDENTE -> APLICADA | CANCELADA
--   APLICADA -> ANULADA (lançamento errado; correção = novo registro com
--               retifica_vacinacao_id apontando para o anulado)
-- ---------------------------------------------------------------------
CREATE TABLE vacinacoes (
  id                     TEXT PRIMARY KEY,
  fazenda_id             TEXT NOT NULL REFERENCES fazendas(id),
  bovino_id              TEXT NOT NULL,
  tipo_vacina_id         TEXT NOT NULL,
  status                 TEXT NOT NULL CHECK (status IN ('PENDENTE','APLICADA','CANCELADA','ANULADA')),
  data_prevista          TEXT CHECK (data_prevista  IS NULL OR date(data_prevista)  IS data_prevista),
  data_aplicacao         TEXT CHECK (data_aplicacao IS NULL OR date(data_aplicacao) IS data_aplicacao),
  numero_dose            INTEGER CHECK (numero_dose IS NULL OR numero_dose >= 1),  -- 1 = primeira; >1 = reforço
  dose                   TEXT,
  lote_produto           TEXT,
  observacoes            TEXT,
  agendado_por           TEXT,
  aplicado_por           TEXT,
  cancelado_em           TEXT,
  cancelado_por          TEXT,
  motivo_cancelamento    TEXT,
  retifica_vacinacao_id  TEXT UNIQUE,
  fonte                  TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por             TEXT,
  atualizado_em          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por         TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, bovino_id)             REFERENCES bovinos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, tipo_vacina_id)        REFERENCES tipos_vacina(fazenda_id, id),
  FOREIGN KEY (fazenda_id, retifica_vacinacao_id) REFERENCES vacinacoes(fazenda_id, id),
  FOREIGN KEY (fazenda_id, agendado_por)          REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, aplicado_por)          REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, cancelado_por)         REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)            REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por)        REFERENCES usuarios(fazenda_id, id),
  CHECK (status <> 'PENDENTE' OR data_prevista IS NOT NULL),
  CHECK (status NOT IN ('APLICADA','ANULADA') OR data_aplicacao IS NOT NULL OR fonte = 'MIGRACAO_V3'),
  CHECK (status IN ('APLICADA','ANULADA') OR data_aplicacao IS NULL),
  CHECK ((status IN ('CANCELADA','ANULADA'))
       = (cancelado_em IS NOT NULL AND coalesce(length(trim(motivo_cancelamento)), 0) > 0))
) STRICT;
-- No máximo um agendamento pendente por animal e vacina.
CREATE UNIQUE INDEX ux_vacinacao_pendente ON vacinacoes(bovino_id, tipo_vacina_id) WHERE status = 'PENDENTE';
CREATE INDEX ix_vacinacoes_bovino ON vacinacoes(bovino_id, tipo_vacina_id, status);
CREATE INDEX ix_vacinacoes_agenda ON vacinacoes(fazenda_id, status, data_prevista);

-- ---------------------------------------------------------------------
-- Medicamentos (cadastro)
-- ---------------------------------------------------------------------
CREATE TABLE medicamentos (
  id                   TEXT PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
  fazenda_id           TEXT NOT NULL REFERENCES fazendas(id),
  nome                 TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(nome)) > 0),
  principio_ativo      TEXT,
  apresentacao         TEXT,
  unidade_dose         TEXT CHECK (unidade_dose IN ('mL','mg','g','UI','dose','comprimido','outro')),
  carencia_carne_dias  INTEGER CHECK (carencia_carne_dias IS NULL OR carencia_carne_dias >= 0),
  carencia_leite_dias  INTEGER CHECK (carencia_leite_dias IS NULL OR carencia_leite_dias >= 0),
  observacoes          TEXT,
  ativo                INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1)),
  inativado_em         TEXT,
  inativado_por        TEXT,
  motivo_inativacao    TEXT,
  fonte                TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em            TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por           TEXT,
  atualizado_em        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por       TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, inativado_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK ((ativo = 1 AND inativado_em IS NULL)
      OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0))
) STRICT;
CREATE UNIQUE INDEX ux_medicamentos_nome_ativo ON medicamentos(fazenda_id, nome) WHERE ativo = 1;

-- ---------------------------------------------------------------------
-- Manejo individual (evento; anulação auditada, nunca edição livre)
-- ---------------------------------------------------------------------
CREATE TABLE manejos (
  id                   TEXT PRIMARY KEY,
  fazenda_id           TEXT NOT NULL REFERENCES fazendas(id),
  bovino_id            TEXT NOT NULL,
  categoria            TEXT NOT NULL CHECK (categoria IN
                         ('Cuidados diários','Lactação','Reprodução','Medicamento','Vermífugo','Outro')),
  descricao            TEXT NOT NULL CHECK (length(trim(descricao)) > 0),
  data_manejo          TEXT NOT NULL CHECK (date(data_manejo) IS data_manejo),
  medicamento_id       TEXT,
  dose                 REAL CHECK (dose IS NULL OR dose > 0),
  unidade_dose         TEXT CHECK (unidade_dose IN ('mL','mg','g','UI','dose','comprimido','outro')),
  via_aplicacao        TEXT,
  status               TEXT NOT NULL DEFAULT 'REGISTRADO' CHECK (status IN ('REGISTRADO','ANULADO')),
  anulado_em           TEXT,
  anulado_por          TEXT,
  motivo_anulacao      TEXT,
  retifica_manejo_id   TEXT UNIQUE,
  registrado_por       TEXT,
  responsavel_email    TEXT,   -- instantâneo do e-mail (preserva o legado da V3)
  fonte                TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em            TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, bovino_id)          REFERENCES bovinos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, medicamento_id)     REFERENCES medicamentos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, retifica_manejo_id) REFERENCES manejos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, registrado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, anulado_por)        REFERENCES usuarios(fazenda_id, id),
  CHECK (registrado_por IS NOT NULL OR fonte = 'MIGRACAO_V3'),
  CHECK ((status = 'ANULADO') = (anulado_em IS NOT NULL AND coalesce(length(trim(motivo_anulacao)), 0) > 0))
) STRICT;
CREATE INDEX ix_manejos_bovino ON manejos(bovino_id, data_manejo);
CREATE INDEX ix_manejos_medicamento ON manejos(medicamento_id) WHERE medicamento_id IS NOT NULL;

-- ---------------------------------------------------------------------
-- Atividades (as "tarefas" da V3)
--   responsavel_id ... FUNCIONÁRIO designado (pode não ter acesso ao sistema)
--   executado_por .... FUNCIONÁRIO que de fato executou
--   concluida_por .... USUÁRIO que registrou a conclusão no sistema
--   criado_por ....... USUÁRIO que lançou a atividade
-- Uma atividade já realizada pode ser lançada diretamente como CONCLUIDA.
-- ---------------------------------------------------------------------
CREATE TABLE atividades (
  id                   TEXT PRIMARY KEY,
  fazenda_id           TEXT NOT NULL REFERENCES fazendas(id),
  descricao            TEXT NOT NULL CHECK (length(trim(descricao)) > 0),
  responsavel_id       TEXT,
  responsavel_email    TEXT,   -- instantâneo (legado V3 pode citar e-mail inexistente)
  prazo                TEXT CHECK (prazo IS NULL OR date(prazo) IS prazo),
  bovino_id            TEXT,
  pasto_id             TEXT,
  status               TEXT NOT NULL DEFAULT 'PENDENTE' CHECK (status IN ('PENDENTE','CONCLUIDA','CANCELADA')),
  executado_por        TEXT,
  data_execucao        TEXT CHECK (data_execucao IS NULL OR date(data_execucao) IS data_execucao),
  observacao_execucao  TEXT,
  concluida_em         TEXT,
  concluida_por        TEXT,
  cancelada_em         TEXT,
  cancelada_por        TEXT,
  motivo_cancelamento  TEXT,
  fonte                TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  criado_em            TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  criado_por           TEXT,
  atualizado_em        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizado_por       TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, responsavel_id) REFERENCES funcionarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, executado_por)  REFERENCES funcionarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, bovino_id)      REFERENCES bovinos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, pasto_id)       REFERENCES pastos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, concluida_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, cancelada_por)  REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, criado_por)     REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, atualizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK (responsavel_id IS NOT NULL OR fonte = 'MIGRACAO_V3'),
  CHECK ((status = 'CONCLUIDA') = (concluida_em IS NOT NULL)),
  CHECK (status <> 'CONCLUIDA' OR fonte = 'MIGRACAO_V3' OR (executado_por IS NOT NULL AND data_execucao IS NOT NULL)),
  CHECK ((status = 'CANCELADA') = (cancelada_em IS NOT NULL AND coalesce(length(trim(motivo_cancelamento)), 0) > 0))
) STRICT;
CREATE INDEX ix_atividades_responsavel ON atividades(fazenda_id, responsavel_id, status);
CREATE INDEX ix_atividades_prazo ON atividades(fazenda_id, status, prazo);

-- ---------------------------------------------------------------------
-- Retificações extraordinárias (autorização prévia de um gerente).
-- Ex.: reverter condição MORTO, corrigir identificação do animal.
-- ---------------------------------------------------------------------
CREATE TABLE retificacoes (
  id                TEXT PRIMARY KEY,
  fazenda_id        TEXT NOT NULL REFERENCES fazendas(id),
  entidade          TEXT NOT NULL CHECK (entidade IN ('bovinos')),
  registro_id       TEXT NOT NULL,
  campo             TEXT NOT NULL CHECK (campo IN ('condicao','identificacao')),
  valor_anterior    TEXT NOT NULL,
  valor_novo        TEXT NOT NULL,
  motivo            TEXT NOT NULL CHECK (length(trim(motivo)) >= 10),
  solicitado_por    TEXT NOT NULL,
  autorizado_por    TEXT NOT NULL,
  criado_em         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  aplicada_em       TEXT,
  FOREIGN KEY (fazenda_id, registro_id)    REFERENCES bovinos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, solicitado_por) REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, autorizado_por) REFERENCES usuarios(fazenda_id, id),
  CHECK (valor_anterior <> valor_novo)
) STRICT;
CREATE INDEX ix_retificacoes_registro ON retificacoes(entidade, registro_id, campo) WHERE aplicada_em IS NULL;

-- ---------------------------------------------------------------------
-- Histórico (linha do tempo de negócio exibida ao usuário; imutável)
-- ---------------------------------------------------------------------
CREATE TABLE historico (
  id                  TEXT PRIMARY KEY,
  fazenda_id          TEXT NOT NULL REFERENCES fazendas(id),
  bovino_id           TEXT,
  tipo_evento         TEXT NOT NULL,
  descricao           TEXT NOT NULL,
  entidade            TEXT,
  registro_id         TEXT,
  usuario_id          TEXT,
  responsavel_email   TEXT,
  referencia_legada   TEXT,   -- valor original do campo "animal" da V3, quando não resolvido
  ocorrido_em         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  fonte               TEXT NOT NULL DEFAULT 'SISTEMA' CHECK (fonte IN ('SISTEMA','MIGRACAO_V3')),
  FOREIGN KEY (fazenda_id, bovino_id)  REFERENCES bovinos(fazenda_id, id),
  FOREIGN KEY (fazenda_id, usuario_id) REFERENCES usuarios(fazenda_id, id)
) STRICT;
CREATE INDEX ix_historico_fazenda_data ON historico(fazenda_id, ocorrido_em DESC);
CREATE INDEX ix_historico_bovino ON historico(bovino_id, ocorrido_em DESC) WHERE bovino_id IS NOT NULL;

-- ---------------------------------------------------------------------
-- Auditoria técnica (antes/depois de cada alteração; imutável)
-- ---------------------------------------------------------------------
CREATE TABLE auditoria (
  id                 INTEGER PRIMARY KEY AUTOINCREMENT,
  fazenda_id         TEXT REFERENCES fazendas(id),
  usuario_id         TEXT REFERENCES usuarios(id),
  entidade           TEXT NOT NULL,
  registro_id        TEXT NOT NULL,
  acao               TEXT NOT NULL CHECK (acao IN ('CRIAR','ALTERAR','INATIVAR','REATIVAR','CANCELAR',
                       'ANULAR','CONCLUIR','APLICAR','RETIFICAR','LOGIN','LOGIN_FALHOU','LOGOUT','MIGRAR')),
  dados_anteriores   TEXT CHECK (dados_anteriores IS NULL OR json_valid(dados_anteriores)),
  dados_novos        TEXT CHECK (dados_novos IS NULL OR json_valid(dados_novos)),
  ip                 TEXT,
  ocorrido_em        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
) STRICT;
CREATE INDEX ix_auditoria_registro ON auditoria(entidade, registro_id);
CREATE INDEX ix_auditoria_fazenda_data ON auditoria(fazenda_id, ocorrido_em);
-- Limitação de tentativas de login (falhas recentes por e-mail e por IP).
CREATE INDEX ix_auditoria_login_email ON auditoria(registro_id, ocorrido_em) WHERE acao = 'LOGIN_FALHOU';
CREATE INDEX ix_auditoria_login_ip    ON auditoria(ip, ocorrido_em)          WHERE acao = 'LOGIN_FALHOU';

-- ---------------------------------------------------------------------
-- Central de notificações (Etapa 3) — somente dados reais.
--   natureza PENDENCIA ... situação calculada a partir do banco (vacina
--                          atrasada, pasto lotado...). Quando a situação deixa
--                          de existir, recebe resolvida_em (pendência
--                          RESOLVIDA é diferente de notificação LIDA).
--   natureza EVENTO ...... fato ocorrido (venda, morte, movimentação...).
-- Visibilidade: destinatario_id (usuário específico) OU quem possui a
-- permissão indicada. O autor de um evento não é notificado do próprio ato.
-- Duplicidade: no máximo uma notificação EM ABERTO por (fazenda, chave).
-- ---------------------------------------------------------------------
CREATE TABLE notificacoes (
  id               TEXT PRIMARY KEY,
  fazenda_id       TEXT NOT NULL REFERENCES fazendas(id),
  chave            TEXT NOT NULL CHECK (length(chave) BETWEEN 1 AND 200),
  tipo             TEXT NOT NULL CHECK (tipo IN ('VACINACAO_ATRASADA','VACINACAO_PROXIMA','ALOCACAO_PENDENTE',
                     'PASTO_LOTADO','PASTO_QUASE_LOTADO','ATIVIDADE_ATRASADA','ATIVIDADE_VENCENDO',
                     'ATIVIDADE_ATRIBUIDA','BOVINO_MORTE','BOVINO_VENDA','CONVITE_PENDENTE','CONVITE_EXPIRADO',
                     'PERMISSOES_ALTERADAS','MOVIMENTACAO_CONCLUIDA')),
  natureza         TEXT NOT NULL CHECK (natureza IN ('PENDENCIA','EVENTO')),
  prioridade       TEXT NOT NULL CHECK (prioridade IN ('ALTA','MEDIA','INFORMATIVA')),
  titulo           TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
  mensagem         TEXT NOT NULL CHECK (length(trim(mensagem)) > 0),
  link             TEXT NOT NULL CHECK (link GLOB '/*'),   -- rota do módulo relacionado
  entidade         TEXT,
  registro_id      TEXT,
  permissao        TEXT REFERENCES permissoes(codigo),
  destinatario_id  TEXT,
  autor_id         TEXT,
  criada_em        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  atualizada_em    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  resolvida_em     TEXT,
  UNIQUE (fazenda_id, id),
  FOREIGN KEY (fazenda_id, destinatario_id) REFERENCES usuarios(fazenda_id, id),
  FOREIGN KEY (fazenda_id, autor_id)        REFERENCES usuarios(fazenda_id, id),
  CHECK (permissao IS NOT NULL OR destinatario_id IS NOT NULL),
  CHECK (natureza = 'PENDENCIA' OR resolvida_em IS NULL)
) STRICT;
CREATE UNIQUE INDEX ux_notificacoes_aberta ON notificacoes(fazenda_id, chave) WHERE resolvida_em IS NULL;
CREATE INDEX ix_notificacoes_fazenda ON notificacoes(fazenda_id, criada_em DESC);

-- Leitura individual (cada usuário marca as suas; nunca apagada).
CREATE TABLE notificacoes_leituras (
  notificacao_id  TEXT NOT NULL REFERENCES notificacoes(id),
  usuario_id      TEXT NOT NULL REFERENCES usuarios(id),
  lida_em         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  PRIMARY KEY (notificacao_id, usuario_id)
) STRICT, WITHOUT ROWID;
CREATE INDEX ix_notificacoes_leituras_usuario ON notificacoes_leituras(usuario_id);

-- ---------------------------------------------------------------------
-- Rastreabilidade da migração V3 -> V4
-- ---------------------------------------------------------------------
CREATE TABLE migracao_execucoes (
  id               TEXT PRIMARY KEY,
  iniciada_em      TEXT NOT NULL,
  concluida_em     TEXT,
  origem_arquivo   TEXT NOT NULL,
  origem_sha256    TEXT NOT NULL,
  origem_bytes     INTEGER NOT NULL,
  versao_script    TEXT NOT NULL,
  resultado        TEXT CHECK (resultado IN ('SUCESSO','SUCESSO_COM_ALERTAS'))
) STRICT;

-- Cópia fiel de cada linha da V3 (exceto hashes de senha), com o destino.
CREATE TABLE legado_registros_v3 (
  tabela_origem    TEXT NOT NULL CHECK (tabela_origem IN ('users','sessions','invites','records')),
  chave_origem     TEXT NOT NULL,
  fazenda_origem   TEXT,
  kind             TEXT,
  dados_json       TEXT NOT NULL,
  destino_tabela   TEXT,
  destino_id       TEXT,
  situacao         TEXT NOT NULL CHECK (situacao IN
                     ('MIGRADO','MIGRADO_COM_AJUSTE','MIGRADO_INATIVO','PRESERVADO_SOMENTE_LEGADO')),
  PRIMARY KEY (tabela_origem, chave_origem)
) STRICT, WITHOUT ROWID;

CREATE TABLE migracao_inconsistencias (
  id               INTEGER PRIMARY KEY AUTOINCREMENT,
  severidade       TEXT NOT NULL CHECK (severidade IN ('ERRO','ALERTA','INFO')),
  codigo           TEXT NOT NULL,
  fazenda_id       TEXT,
  kind             TEXT,
  registro_origem  TEXT,
  descricao        TEXT NOT NULL,
  acao_tomada      TEXT NOT NULL
) STRICT;
CREATE INDEX ix_inconsistencias_codigo ON migracao_inconsistencias(codigo);

-- ---------------------------------------------------------------------
-- Dados de referência
-- ---------------------------------------------------------------------
INSERT INTO perfis(codigo, nome) VALUES ('gerente','Gerente'), ('funcionario','Funcionário');

-- Catálogo de permissões por módulo (Etapa 3: consulta, cadastro, edição,
-- ativação, inativação e operações específicas separadas).
INSERT INTO permissoes(codigo, modulo, ordem, descricao, delegavel) VALUES
 ('painel.consultar',         'Painel de controle', 10, 'Consultar o painel de controle', 1),
 ('bovinos.consultar',        'Bovinos',            20, 'Consultar bovinos e fichas', 1),
 ('bovinos.cadastrar',        'Bovinos',            21, 'Cadastrar bovino (sempre pendente de alocação)', 1),
 ('bovinos.editar',           'Bovinos',            22, 'Editar dados cadastrais do bovino (sem pasto)', 1),
 ('bovinos.inativar',         'Bovinos',            23, 'Inativar cadastro de bovino', 1),
 ('bovinos.reativar',         'Bovinos',            24, 'Reativar cadastro de bovino', 1),
 ('bovinos.venda',            'Bovinos',            25, 'Registrar venda', 1),
 ('bovinos.morte',            'Bovinos',            26, 'Registrar morte', 1),
 ('bovinos.retificar',        'Bovinos',            27, 'Autorizar retificação extraordinária (desfazer venda/morte, corrigir identificação)', 0),
 ('pastos.consultar',         'Pastos',             30, 'Consultar pastos e ocupação', 1),
 ('pastos.cadastrar',         'Pastos',             31, 'Cadastrar pasto', 1),
 ('pastos.editar',            'Pastos',             32, 'Editar pasto', 1),
 ('pastos.inativar',          'Pastos',             33, 'Inativar pasto', 1),
 ('pastos.reativar',          'Pastos',             34, 'Reativar pasto', 1),
 ('movimentacoes.consultar',  'Movimentações',      40, 'Consultar movimentações de pasto', 1),
 ('movimentacoes.registrar',  'Movimentações',      41, 'Alocar e transferir animais (individual ou coletiva)', 1),
 ('movimentacoes.estornar',   'Movimentações',      42, 'Estornar movimentação', 1),
 ('vacinas.consultar',        'Tipos de vacina',    50, 'Consultar tipos de vacina', 1),
 ('vacinas.cadastrar',        'Tipos de vacina',    51, 'Cadastrar tipo de vacina', 1),
 ('vacinas.editar',           'Tipos de vacina',    52, 'Editar tipo de vacina', 1),
 ('vacinas.inativar',         'Tipos de vacina',    53, 'Inativar tipo de vacina', 1),
 ('vacinas.reativar',         'Tipos de vacina',    54, 'Reativar tipo de vacina', 1),
 ('vacinacoes.consultar',     'Vacinações',         60, 'Consultar vacinações e pendências', 1),
 ('vacinacoes.agendar',       'Vacinações',         61, 'Agendar vacinação', 1),
 ('vacinacoes.aplicar',       'Vacinações',         62, 'Registrar aplicação de vacina (direta ou agendada)', 1),
 ('vacinacoes.cancelar',      'Vacinações',         63, 'Cancelar agendamento', 1),
 ('vacinacoes.anular',        'Vacinações',         64, 'Anular ou retificar aplicação lançada por engano', 1),
 ('manejos.consultar',        'Manejo',             70, 'Consultar manejos', 1),
 ('manejos.registrar',        'Manejo',             71, 'Registrar manejo (lactação, reprodução, medicamento, vermifugação...)', 1),
 ('manejos.anular',           'Manejo',             72, 'Anular manejo lançado por engano', 1),
 ('medicamentos.consultar',   'Medicamentos',       80, 'Consultar medicamentos', 1),
 ('medicamentos.cadastrar',   'Medicamentos',       81, 'Cadastrar medicamento', 1),
 ('medicamentos.editar',      'Medicamentos',       82, 'Editar medicamento', 1),
 ('medicamentos.inativar',    'Medicamentos',       83, 'Inativar medicamento', 1),
 ('medicamentos.reativar',    'Medicamentos',       84, 'Reativar medicamento', 1),
 ('atividades.consultar',     'Atividades',         90, 'Consultar todas as atividades (sem ela, apenas as próprias)', 1),
 ('atividades.cadastrar',     'Atividades',         91, 'Distribuir atividades e lançar atividades realizadas', 1),
 ('atividades.concluir',      'Atividades',         92, 'Concluir atividades atribuídas a si', 1),
 ('atividades.cancelar',      'Atividades',         93, 'Cancelar atividades', 1),
 ('historico.consultar',      'Histórico',         100, 'Consultar o histórico de eventos', 1),
 ('notificacoes.consultar',   'Notificações',      110, 'Receber e consultar notificações', 1),
 -- Exclusivas do gerente (não delegáveis a funcionários).
 ('equipe.gerenciar',         'Gestão (exclusivo do gerente)', 120, 'Cadastrar funcionários, conceder acesso e permissões', 0),
 ('fazenda.gerenciar',        'Gestão (exclusivo do gerente)', 121, 'Alterar, inativar e reativar a fazenda', 0),
 ('auditoria.consultar',      'Gestão (exclusivo do gerente)', 122, 'Consultar auditoria', 0);

-- Gerente: todas as permissões.
INSERT INTO perfil_permissoes(perfil, permissao) SELECT 'gerente', codigo FROM permissoes;
-- Funcionário: menor privilégio. Nenhum módulo operacional é liberado
-- automaticamente — nem para consulta. Por padrão o funcionário só vê e
-- conclui as PRÓPRIAS atividades e recebe as próprias notificações; todo o
-- resto (consulta, cadastro, edição, venda, morte...) é concedido
-- individualmente pelo gerente.
INSERT INTO perfil_permissoes(perfil, permissao) VALUES
 ('funcionario','atividades.concluir'),
 ('funcionario','notificacoes.consultar');
