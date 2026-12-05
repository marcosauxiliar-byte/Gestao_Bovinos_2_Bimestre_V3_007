# 04 — Banco de dados (extraído do schema real)

> Documento **gerado automaticamente** por `scripts/extrair_documentacao.py`: um banco vazio é criado pelo próprio `BancoDados.inicializar()` (arquivos `backend/v4/schema_tabelas.sql` e `schema_regras.sql`) e lido com `PRAGMA table_info`, `foreign_key_list`, `index_list` e `sqlite_master`. Não editar à mão.

SGBD: **SQLite 3.53.4** (tabelas `STRICT`, chaves estrangeiras ativas, modo WAL). Versão do schema: **5** — Modelagem relacional V4 (Etapa 1, revisada nas Etapas 2 e 3).

## Totais

| Objeto | Quantidade |
|---|---|
| Tabelas da aplicação | **26** |
| Tabelas internas do SQLite | 1 (`sqlite_sequence`) |
| Total em `sqlite_master` (type = table) | 27 |
| Triggers (regras de integridade) | 122 |
| Índices declarados (`CREATE INDEX`) | 34 |
| Índices automáticos (PK/UNIQUE) | 36 |

### Por que 27 tabelas foram informadas antes e agora são 26

A contagem anterior (27) foi feita com `SELECT count(*) FROM sqlite_master WHERE type = 'table'`, que inclui a tabela interna **`sqlite_sequence`**. O SQLite cria essa tabela sozinho quando alguma tabela usa `INTEGER PRIMARY KEY AUTOINCREMENT` (aqui: `auditoria` e `migracao_inconsistencias`); ela guarda o último número gerado e não faz parte do modelo. Nenhuma tabela foi removida: o schema declara **26** `CREATE TABLE`, e esse é o número correto para o modelo de dados e o diagrama ER.

## Tabelas por grupo

| Grupo | Tabelas |
|---|---|
| Acesso e organização | `fazendas`, `perfis`, `permissoes`, `perfil_permissoes`, `usuarios`, `sessoes`, `convites`, `funcionarios`, `funcionario_permissoes` |
| Rebanho e pastos | `pastos`, `bovinos`, `movimentacoes`, `retificacoes` |
| Sanidade e manejo | `tipos_vacina`, `vacinacoes`, `medicamentos`, `manejos` |
| Operação e comunicação | `atividades`, `notificacoes`, `notificacoes_leituras` |
| Rastreabilidade | `historico`, `auditoria` |
| Controle de schema e migração V3→V4 | `schema_versao`, `legado_registros_v3`, `migracao_execucoes`, `migracao_inconsistencias` |

## Relacionamentos e cardinalidades

Leitura: "**1** registro da tabela referenciada se relaciona com **0..N** registros da tabela que contém a chave estrangeira". `0..1` no lado referenciado indica FK opcional (coluna aceita nulo). Quase todas as FKs são **compostas com `fazenda_id`**: além de apontar o registro, garantem que ele pertence à mesma propriedade (isolamento entre fazendas no próprio banco).

| Tabela referenciada | Card. | Tabela com a FK | Card. | Colunas da FK → colunas referenciadas | ON DELETE |
|---|---|---|---|---|---|
| `bovinos` | 0..1 | `atividades` | 0..N | `fazenda_id, bovino_id` → `fazenda_id, id` | NO ACTION |
| `bovinos` | 0..1 | `historico` | 0..N | `fazenda_id, bovino_id` → `fazenda_id, id` | NO ACTION |
| `bovinos` | 1 | `manejos` | 0..N | `fazenda_id, bovino_id` → `fazenda_id, id` | NO ACTION |
| `bovinos` | 1 | `movimentacoes` | 0..N | `fazenda_id, bovino_id` → `fazenda_id, id` | NO ACTION |
| `bovinos` | 1 | `retificacoes` | 0..N | `fazenda_id, registro_id` → `fazenda_id, id` | NO ACTION |
| `bovinos` | 1 | `vacinacoes` | 0..N | `fazenda_id, bovino_id` → `fazenda_id, id` | NO ACTION |
| `fazendas` | 1 | `atividades` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 0..1 | `auditoria` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `bovinos` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `convites` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `funcionario_permissoes` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `funcionarios` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `historico` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `manejos` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `medicamentos` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `movimentacoes` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `notificacoes` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `pastos` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `retificacoes` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `tipos_vacina` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `usuarios` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `fazendas` | 1 | `vacinacoes` | 0..N | `fazenda_id` → `id` | NO ACTION |
| `funcionarios` | 0..1 | `atividades` | 0..N | `fazenda_id, executado_por` → `fazenda_id, id` | NO ACTION |
| `funcionarios` | 0..1 | `atividades` | 0..N | `fazenda_id, responsavel_id` → `fazenda_id, id` | NO ACTION |
| `funcionarios` | 0..1 | `convites` | 0..N | `fazenda_id, funcionario_id` → `fazenda_id, id` | NO ACTION |
| `funcionarios` | 1 | `funcionario_permissoes` | 0..N | `fazenda_id, funcionario_id` → `fazenda_id, id` | NO ACTION |
| `manejos` | 0..1 | `manejos` | 0..1 | `fazenda_id, retifica_manejo_id` → `fazenda_id, id` | NO ACTION |
| `medicamentos` | 0..1 | `manejos` | 0..N | `fazenda_id, medicamento_id` → `fazenda_id, id` | NO ACTION |
| `movimentacoes` | 0..1 | `movimentacoes` | 0..1 | `fazenda_id, movimentacao_estornada_id` → `fazenda_id, id` | NO ACTION |
| `notificacoes` | 1 | `notificacoes_leituras` | 0..N | `notificacao_id` → `id` | NO ACTION |
| `pastos` | 0..1 | `atividades` | 0..N | `fazenda_id, pasto_id` → `fazenda_id, id` | NO ACTION |
| `pastos` | 0..1 | `bovinos` | 0..N | `fazenda_id, pasto_id` → `fazenda_id, id` | NO ACTION |
| `pastos` | 0..1 | `movimentacoes` | 0..N | `fazenda_id, pasto_destino_id` → `fazenda_id, id` | NO ACTION |
| `pastos` | 0..1 | `movimentacoes` | 0..N | `fazenda_id, pasto_origem_id` → `fazenda_id, id` | NO ACTION |
| `perfis` | 1 | `convites` | 0..N | `perfil` → `codigo` | NO ACTION |
| `perfis` | 1 | `perfil_permissoes` | 0..N | `perfil` → `codigo` | NO ACTION |
| `perfis` | 1 | `usuarios` | 0..N | `perfil` → `codigo` | NO ACTION |
| `permissoes` | 1 | `funcionario_permissoes` | 0..N | `permissao` → `codigo` | NO ACTION |
| `permissoes` | 0..1 | `notificacoes` | 0..N | `permissao` → `codigo` | NO ACTION |
| `permissoes` | 1 | `perfil_permissoes` | 0..N | `permissao` → `codigo` | NO ACTION |
| `tipos_vacina` | 1 | `vacinacoes` | 0..N | `fazenda_id, tipo_vacina_id` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `atividades` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `atividades` | 0..N | `fazenda_id, cancelada_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `atividades` | 0..N | `fazenda_id, concluida_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `atividades` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `auditoria` | 0..N | `usuario_id` → `id` | NO ACTION |
| `usuarios` | 0..1 | `bovinos` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `bovinos` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `bovinos` | 0..N | `fazenda_id, inativado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `convites` | 0..N | `fazenda_id, cancelado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `convites` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `convites` | 0..N | `fazenda_id, usado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `fazendas` | 0..N | `atualizado_por` → `id` | NO ACTION |
| `usuarios` | 0..1 | `fazendas` | 0..N | `inativado_por` → `id` | NO ACTION |
| `usuarios` | 1 | `funcionario_permissoes` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `funcionarios` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `funcionarios` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `funcionarios` | 0..N | `fazenda_id, inativado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `funcionarios` | 0..1 | `fazenda_id, usuario_id` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `historico` | 0..N | `fazenda_id, usuario_id` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `manejos` | 0..N | `fazenda_id, anulado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `manejos` | 0..N | `fazenda_id, registrado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `medicamentos` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `medicamentos` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `medicamentos` | 0..N | `fazenda_id, inativado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `movimentacoes` | 0..N | `fazenda_id, registrado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `notificacoes` | 0..N | `fazenda_id, autor_id` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `notificacoes` | 0..N | `fazenda_id, destinatario_id` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 1 | `notificacoes_leituras` | 0..N | `usuario_id` → `id` | NO ACTION |
| `usuarios` | 0..1 | `pastos` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `pastos` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `pastos` | 0..N | `fazenda_id, inativado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 1 | `retificacoes` | 0..N | `fazenda_id, autorizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 1 | `retificacoes` | 0..N | `fazenda_id, solicitado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 1 | `sessoes` | 0..N | `usuario_id` → `id` | NO ACTION |
| `usuarios` | 0..1 | `tipos_vacina` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `tipos_vacina` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `tipos_vacina` | 0..N | `fazenda_id, inativado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `usuarios` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `usuarios` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `usuarios` | 0..N | `fazenda_id, inativado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `vacinacoes` | 0..N | `fazenda_id, agendado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `vacinacoes` | 0..N | `fazenda_id, aplicado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `vacinacoes` | 0..N | `fazenda_id, atualizado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `vacinacoes` | 0..N | `fazenda_id, cancelado_por` → `fazenda_id, id` | NO ACTION |
| `usuarios` | 0..1 | `vacinacoes` | 0..N | `fazenda_id, criado_por` → `fazenda_id, id` | NO ACTION |
| `vacinacoes` | 0..1 | `vacinacoes` | 0..1 | `fazenda_id, retifica_vacinacao_id` → `fazenda_id, id` | NO ACTION |

Total: 87 chaves estrangeiras. Nenhuma usa `ON DELETE CASCADE`: exclusões são bloqueadas por triggers (ver adiante), preservando o histórico.

## Dicionário de dados


### `atividades`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 8 FK(s) composta(s) (mesma fazenda) |
| `descricao` | TEXT | sim |  |  |
| `responsavel_id` | TEXT | não |  | FK → `funcionarios.id` |
| `responsavel_email` | TEXT | não |  |  |
| `prazo` | TEXT | não |  |  |
| `bovino_id` | TEXT | não |  | FK → `bovinos.id` |
| `pasto_id` | TEXT | não |  | FK → `pastos.id` |
| `status` | TEXT | sim | 'PENDENTE' |  |
| `executado_por` | TEXT | não |  | FK → `funcionarios.id` |
| `data_execucao` | TEXT | não |  |  |
| `observacao_execucao` | TEXT | não |  |  |
| `concluida_em` | TEXT | não |  |  |
| `concluida_por` | TEXT | não |  | FK → `usuarios.id` |
| `cancelada_em` | TEXT | não |  |  |
| `cancelada_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_cancelamento` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, id)`

**Restrições CHECK:**

- `length(trim(descricao)) > 0`
- `prazo IS NULL OR date(prazo) IS prazo`
- `status IN ('PENDENTE','CONCLUIDA','CANCELADA')`
- `data_execucao IS NULL OR date(data_execucao) IS data_execucao`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `responsavel_id IS NOT NULL OR fonte = 'MIGRACAO_V3'`
- `(status = 'CONCLUIDA') = (concluida_em IS NOT NULL)`
- `status <> 'CONCLUIDA' OR fonte = 'MIGRACAO_V3' OR (executado_por IS NOT NULL AND data_execucao IS NOT NULL)`
- `(status = 'CANCELADA') = (cancelada_em IS NOT NULL AND coalesce(length(trim(motivo_cancelamento)), 0) > 0)`

**Índices:** `ix_atividades_responsavel`; `ix_atividades_prazo`

**Triggers (10):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_atividades_execucao` | BEFORE UPDATE OF EXECUTADO_POR, DATA_EXECUCAO | Funcionário executor inexistente ou inativo / A data de execução não pode ser futura |
| `tr_atividades_final_imutavel` | BEFORE UPDATE | Atividade concluída ou cancelada é imutável |
| `tr_atividades_validar_insert` | BEFORE INSERT | Atividade nova deve ser pendente ou já realizada / Responsável inexistente ou inativo / Funcionário executor inexistente ou inativo / A data de execução não pode ser futura |
| `tr_aud_atividades_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_atividades_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_atividades` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_atividades` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_atividade_insert` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_atividade_status` | AFTER UPDATE OF STATUS | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_atividades` | BEFORE DELETE | Exclusão definitiva proibida: cancele a atividade |

### `auditoria`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | INTEGER | sim |  | PK |
| `fazenda_id` | TEXT | não |  | FK → `fazendas.id` |
| `usuario_id` | TEXT | não |  | FK → `usuarios.id` |
| `entidade` | TEXT | sim |  |  |
| `registro_id` | TEXT | sim |  |  |
| `acao` | TEXT | sim |  |  |
| `dados_anteriores` | TEXT | não |  |  |
| `dados_novos` | TEXT | não |  |  |
| `ip` | TEXT | não |  |  |
| `ocorrido_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |

**Restrições CHECK:**

- `acao IN ('CRIAR','ALTERAR','INATIVAR','REATIVAR','CANCELAR', 'ANULAR','CONCLUIR','APLICAR','RETIFICAR','LOGIN','LOGIN_FALHOU','LOGOUT','MIGRAR')`
- `dados_anteriores IS NULL OR json_valid(dados_anteriores)`
- `dados_novos IS NULL OR json_valid(dados_novos)`

**Índices:** `ix_auditoria_registro`; `ix_auditoria_fazenda_data`; `ix_auditoria_login_email`; `ix_auditoria_login_ip`

**Triggers (2):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_imutavel_auditoria` | BEFORE UPDATE | Auditoria é imutável |
| `tr_proibir_delete_auditoria` | BEFORE DELETE | Auditoria é imutável |

### `bovinos`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 4 FK(s) composta(s) (mesma fazenda) |
| `identificacao` | TEXT | sim |  |  |
| `marca` | TEXT | não |  |  |
| `sexo` | TEXT | não |  |  |
| `raca` | TEXT | não |  |  |
| `data_nascimento` | TEXT | não |  |  |
| `peso_kg` | REAL | não |  |  |
| `pasto_id` | TEXT | não |  | FK → `pastos.id` |
| `condicao` | TEXT | sim | 'VIVO' |  |
| `data_baixa` | TEXT | não |  |  |
| `motivo_baixa` | TEXT | não |  |  |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, identificacao)`; `(fazenda_id, id)`

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `length(trim(identificacao)) > 0`
- `sexo IN ('Fêmea','Macho')`
- `data_nascimento IS NULL OR date(data_nascimento) IS data_nascimento`
- `peso_kg IS NULL OR peso_kg > 0`
- `condicao IN ('VIVO','VENDIDO','MORTO')`
- `data_baixa IS NULL OR date(data_baixa) IS data_baixa`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `pasto_id IS NULL OR (ativo = 1 AND condicao = 'VIVO')`
- `(condicao = 'VIVO' AND data_baixa IS NULL AND motivo_baixa IS NULL) OR (condicao <> 'VIVO' AND (data_baixa IS NOT NULL OR fonte = 'MIGRACAO_V3'))`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Índices:** `ix_bovinos_pasto`; `ix_bovinos_situacao`

**Triggers (16):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_bovinos_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_bovinos_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_bovinos_baixa_futura` | BEFORE UPDATE OF DATA_BAIXA | A data da baixa não pode ser posterior à data atual |
| `tr_bovinos_baixa_irreversivel` | BEFORE UPDATE OF CONDICAO | Venda ou morte só pode ser desfeita por retificação autorizada pelo gerente |
| `tr_bovinos_cadastro_inicial` | BEFORE INSERT | Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial / Todo bovino novo deve ser cadastrado ativo e na condição VIVO / Informe identificação, sexo, raça, nascimento, peso e usuário responsável / A data de nascimento não pode ser posterior à data atual |
| `tr_bovinos_identificacao_fixa` | BEFORE UPDATE OF IDENTIFICACAO | A identificação do bovino só pode ser corrigida por retificação autorizada |
| `tr_bovinos_nascimento_futuro` | BEFORE UPDATE OF DATA_NASCIMENTO | A data de nascimento não pode ser posterior à data atual |
| `tr_bovinos_pasto_somente_por_movimentacao` | BEFORE UPDATE OF PASTO_ID | O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos |
| `tr_bovinos_retificacao_aplicada` | AFTER UPDATE OF CONDICAO, IDENTIFICACAO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_bovinos` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_bovinos` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_bovino_ativo` | AFTER UPDATE OF ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_bovino_cadastro` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_bovino_condicao` | AFTER UPDATE OF CONDICAO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_bovino_dados` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_bovinos` | BEFORE DELETE | Exclusão definitiva proibida: inative o bovino ou registre a baixa |

### `convites`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 4 FK(s) composta(s) (mesma fazenda) |
| `codigo_hash` | TEXT | sim |  |  |
| `email` | TEXT | sim |  |  |
| `perfil` | TEXT | sim | 'funcionario' | FK → `perfis.codigo` |
| `funcionario_id` | TEXT | não |  | FK → `funcionarios.id` |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `expira_em` | TEXT | sim |  |  |
| `usado_em` | TEXT | não |  |  |
| `usado_por` | TEXT | não |  | FK → `usuarios.id` |
| `cancelado_em` | TEXT | não |  |  |
| `cancelado_por` | TEXT | não |  | FK → `usuarios.id` |
| `fonte` | TEXT | sim | 'SISTEMA' |  |

**Unicidade:** `(codigo_hash)`

**Restrições CHECK:**

- `length(codigo_hash) = 64`
- `email LIKE '%_@_%'`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `funcionario_id IS NOT NULL OR fonte = 'MIGRACAO_V3'`
- `NOT (usado_em IS NOT NULL AND cancelado_em IS NOT NULL)`

**Índices:** `ix_convites_email`; `ix_convites_fazenda`

**Triggers (3):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_chave_fixa_convites` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_convites` | BEFORE INSERT | Fonte de dados inválida |
| `tr_proibir_delete_convites` | BEFORE DELETE | Exclusão definitiva proibida: cancele o convite |

### `fazendas`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `nome` | TEXT | sim |  |  |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `length(trim(nome)) > 0`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Triggers (6):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_fazendas_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_fazendas_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_fazendas` | BEFORE UPDATE OF ID | Identificador imutável |
| `tr_fazendas_inativar_revoga_sessoes` | AFTER UPDATE OF ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_fonte_fazendas` | BEFORE INSERT | Fonte de dados inválida |
| `tr_proibir_delete_fazendas` | BEFORE DELETE | Exclusão definitiva proibida: inative a fazenda |

### `funcionario_permissoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 2 FK(s) composta(s) (mesma fazenda) |
| `funcionario_id` | TEXT | sim |  | PK; FK → `funcionarios.id` |
| `permissao` | TEXT | sim |  | PK; FK → `permissoes.codigo` |
| `concedida` | INTEGER | sim |  |  |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | sim |  | FK → `usuarios.id` |

**Restrições CHECK:**

- `concedida IN (0,1)`

**Triggers (5):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_func_permissoes_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_func_permissoes_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_func_permissoes_validar_ins` | BEFORE INSERT | O gerente possui todas as permissões; permissões específicas valem só para funcionários / Esta permissão é exclusiva do gerente e não pode ser concedida |
| `tr_func_permissoes_validar_upd` | BEFORE UPDATE | Funcionário, fazenda e permissão são imutáveis / Esta permissão é exclusiva do gerente e não pode ser concedida |
| `tr_proibir_delete_func_perm` | BEFORE DELETE | Exclusão definitiva proibida: revogue a permissão |

### `funcionarios`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 4 FK(s) composta(s) (mesma fazenda) |
| `nome` | TEXT | sim |  |  |
| `funcao` | TEXT | sim |  |  |
| `tipo_vinculo` | TEXT | sim |  |  |
| `telefone` | TEXT | não |  |  |
| `cpf` | TEXT | não |  |  |
| `email` | TEXT | não |  |  |
| `data_inicio` | TEXT | sim |  |  |
| `data_encerramento` | TEXT | não |  |  |
| `observacoes` | TEXT | não |  |  |
| `acesso_sistema` | INTEGER | sim | 0 |  |
| `usuario_id` | TEXT | não |  | FK → `usuarios.id` |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, cpf)` — somente onde `cpf IS NOT NULL`; `(fazenda_id, id)`; `(usuario_id)`

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `length(trim(nome)) > 0`
- `length(trim(funcao)) > 0`
- `tipo_vinculo IN ('Proprietário','CLT','Diarista','Temporário','Terceirizado','Familiar','Outro')`
- `telefone IS NULL OR (length(telefone) BETWEEN 8 AND 20)`
- `cpf IS NULL OR (length(cpf) = 11 AND cpf NOT GLOB '*[^0-9]*')`
- `email IS NULL OR (email = lower(trim(email)) AND email LIKE '%_@_%')`
- `date(data_inicio) IS data_inicio`
- `data_encerramento IS NULL OR date(data_encerramento) IS data_encerramento`
- `acesso_sistema IN (0,1)`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `data_encerramento IS NULL OR data_encerramento >= data_inicio`
- `acesso_sistema = 0 OR email IS NOT NULL`
- `ativo = 1 OR acesso_sistema = 0`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Índices:** `ix_funcionarios_fazenda`; `ux_funcionarios_cpf` (único)

**Triggers (7):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_funcionarios_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_funcionarios_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_funcionarios` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_funcionarios` | BEFORE INSERT | Fonte de dados inválida |
| `tr_funcionarios_conta_fixa` | BEFORE UPDATE OF USUARIO_ID | A conta de acesso vinculada ao funcionário não pode ser trocada |
| `tr_funcionarios_revogar_acesso` | AFTER UPDATE OF ACESSO_SISTEMA, ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_funcionarios` | BEFORE DELETE | Exclusão definitiva proibida: inative o funcionário |

### `historico`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 2 FK(s) composta(s) (mesma fazenda) |
| `bovino_id` | TEXT | não |  | FK → `bovinos.id` |
| `tipo_evento` | TEXT | sim |  |  |
| `descricao` | TEXT | sim |  |  |
| `entidade` | TEXT | não |  |  |
| `registro_id` | TEXT | não |  |  |
| `usuario_id` | TEXT | não |  | FK → `usuarios.id` |
| `responsavel_email` | TEXT | não |  |  |
| `referencia_legada` | TEXT | não |  |  |
| `ocorrido_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |

**Restrições CHECK:**

- `fonte IN ('SISTEMA','MIGRACAO_V3')`

**Índices:** `ix_historico_fazenda_data`; `ix_historico_bovino`

**Triggers (3):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_fonte_historico` | BEFORE INSERT | Fonte de dados inválida |
| `tr_imutavel_historico` | BEFORE UPDATE | Histórico é imutável |
| `tr_proibir_delete_historico` | BEFORE DELETE | Histórico é imutável |

### `legado_registros_v3`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `tabela_origem` | TEXT | sim |  | PK |
| `chave_origem` | TEXT | sim |  | PK |
| `fazenda_origem` | TEXT | não |  |  |
| `kind` | TEXT | não |  |  |
| `dados_json` | TEXT | sim |  |  |
| `destino_tabela` | TEXT | não |  |  |
| `destino_id` | TEXT | não |  |  |
| `situacao` | TEXT | sim |  |  |

**Restrições CHECK:**

- `tabela_origem IN ('users','sessions','invites','records')`
- `situacao IN ('MIGRADO','MIGRADO_COM_AJUSTE','MIGRADO_INATIVO','PRESERVADO_SOMENTE_LEGADO')`

**Triggers (2):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_imutavel_legado` | BEFORE UPDATE | Legado da V3 é imutável |
| `tr_proibir_delete_legado` | BEFORE DELETE | Legado da V3 é imutável |

### `manejos`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 5 FK(s) composta(s) (mesma fazenda) |
| `bovino_id` | TEXT | sim |  | FK → `bovinos.id` |
| `categoria` | TEXT | sim |  |  |
| `descricao` | TEXT | sim |  |  |
| `data_manejo` | TEXT | sim |  |  |
| `medicamento_id` | TEXT | não |  | FK → `medicamentos.id` |
| `dose` | REAL | não |  |  |
| `unidade_dose` | TEXT | não |  |  |
| `via_aplicacao` | TEXT | não |  |  |
| `status` | TEXT | sim | 'REGISTRADO' |  |
| `anulado_em` | TEXT | não |  |  |
| `anulado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_anulacao` | TEXT | não |  |  |
| `retifica_manejo_id` | TEXT | não |  | FK → `manejos.id` |
| `registrado_por` | TEXT | não |  | FK → `usuarios.id` |
| `responsavel_email` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |

**Unicidade:** `(fazenda_id, id)`; `(retifica_manejo_id)`

**Restrições CHECK:**

- `categoria IN ('Cuidados diários','Lactação','Reprodução','Medicamento','Vermífugo','Outro')`
- `length(trim(descricao)) > 0`
- `date(data_manejo) IS data_manejo`
- `dose IS NULL OR dose > 0`
- `unidade_dose IN ('mL','mg','g','UI','dose','comprimido','outro')`
- `status IN ('REGISTRADO','ANULADO')`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `registrado_por IS NOT NULL OR fonte = 'MIGRACAO_V3'`
- `(status = 'ANULADO') = (anulado_em IS NOT NULL AND coalesce(length(trim(motivo_anulacao)), 0) > 0)`

**Índices:** `ix_manejos_bovino`; `ix_manejos_medicamento`

**Triggers (9):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_manejos_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_manejos_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_manejos` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_manejos` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_manejo_anulado` | AFTER UPDATE OF STATUS | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_manejo_insert` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_manejos_somente_anulacao` | BEFORE UPDATE | Manejo registrado não pode ser editado; apenas anulado com motivo |
| `tr_manejos_validar_insert` | BEFORE INSERT | Bovino com cadastro inativo não recebe manejo / Data de manejo futura / Medicamento inativo / Manejo novo deve ter status REGISTRADO / A retificação deve referenciar um manejo ANULADO do mesmo animal |
| `tr_proibir_delete_manejos` | BEFORE DELETE | Exclusão definitiva proibida: anule o manejo |

### `medicamentos`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 3 FK(s) composta(s) (mesma fazenda) |
| `nome` | TEXT | sim |  |  |
| `principio_ativo` | TEXT | não |  |  |
| `apresentacao` | TEXT | não |  |  |
| `unidade_dose` | TEXT | não |  |  |
| `carencia_carne_dias` | INTEGER | não |  |  |
| `carencia_leite_dias` | INTEGER | não |  |  |
| `observacoes` | TEXT | não |  |  |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, nome)` — somente onde `ativo = 1`; `(fazenda_id, id)`

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `length(trim(nome)) > 0`
- `unidade_dose IN ('mL','mg','g','UI','dose','comprimido','outro')`
- `carencia_carne_dias IS NULL OR carencia_carne_dias >= 0`
- `carencia_leite_dias IS NULL OR carencia_leite_dias >= 0`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Índices:** `ux_medicamentos_nome_ativo` (único)

**Triggers (7):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_medicamentos_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_medicamentos_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_medicamentos` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_medicamentos` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_medicamento_ativo` | AFTER UPDATE OF ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_medicamento_insert` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_medicamentos` | BEFORE DELETE | Exclusão definitiva proibida: inative o medicamento |

### `migracao_execucoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `iniciada_em` | TEXT | sim |  |  |
| `concluida_em` | TEXT | não |  |  |
| `origem_arquivo` | TEXT | sim |  |  |
| `origem_sha256` | TEXT | sim |  |  |
| `origem_bytes` | INTEGER | sim |  |  |
| `versao_script` | TEXT | sim |  |  |
| `resultado` | TEXT | não |  |  |

**Restrições CHECK:**

- `resultado IN ('SUCESSO','SUCESSO_COM_ALERTAS')`

**Triggers (1):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_proibir_delete_migr_exec` | BEFORE DELETE | Relatório de migração é imutável |

### `migracao_inconsistencias`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | INTEGER | sim |  | PK |
| `severidade` | TEXT | sim |  |  |
| `codigo` | TEXT | sim |  |  |
| `fazenda_id` | TEXT | não |  |  |
| `kind` | TEXT | não |  |  |
| `registro_origem` | TEXT | não |  |  |
| `descricao` | TEXT | sim |  |  |
| `acao_tomada` | TEXT | sim |  |  |

**Restrições CHECK:**

- `severidade IN ('ERRO','ALERTA','INFO')`

**Índices:** `ix_inconsistencias_codigo`

**Triggers (2):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_imutavel_inconsist` | BEFORE UPDATE | Relatório de migração é imutável |
| `tr_proibir_delete_inconsist` | BEFORE DELETE | Relatório de migração é imutável |

### `movimentacoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 5 FK(s) composta(s) (mesma fazenda) |
| `bovino_id` | TEXT | sim |  | FK → `bovinos.id` |
| `tipo` | TEXT | sim |  |  |
| `pasto_origem_id` | TEXT | não |  | FK → `pastos.id` |
| `pasto_destino_id` | TEXT | não |  | FK → `pastos.id` |
| `lote_id` | TEXT | não |  |  |
| `motivo` | TEXT | não |  |  |
| `movimentacao_estornada_id` | TEXT | não |  | FK → `movimentacoes.id` |
| `data_movimentacao` | TEXT | não | date('now','-3 hours') |  |
| `ocorrido_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `registrado_por` | TEXT | não |  | FK → `usuarios.id` |
| `fonte` | TEXT | sim | 'SISTEMA' |  |

**Unicidade:** `(fazenda_id, id)`; `(movimentacao_estornada_id)`

**Restrições CHECK:**

- `tipo IN ('ALOCACAO','TRANSFERENCIA','SAIDA','ESTORNO','MIGRACAO')`
- `data_movimentacao IS NULL OR date(data_movimentacao) IS data_movimentacao`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `pasto_origem_id IS NOT pasto_destino_id`
- `tipo <> 'ALOCACAO' OR (pasto_origem_id IS NULL AND pasto_destino_id IS NOT NULL)`
- `tipo <> 'TRANSFERENCIA' OR (pasto_origem_id IS NOT NULL AND pasto_destino_id IS NOT NULL)`
- `tipo <> 'SAIDA' OR (pasto_origem_id IS NOT NULL AND pasto_destino_id IS NULL)`
- `(tipo = 'ESTORNO') = (movimentacao_estornada_id IS NOT NULL)`
- `tipo <> 'ESTORNO' OR coalesce(length(trim(motivo)), 0) > 0`
- `(tipo = 'MIGRACAO') = (fonte = 'MIGRACAO_V3')`
- `registrado_por IS NOT NULL OR fonte = 'MIGRACAO_V3'`
- `data_movimentacao IS NOT NULL OR fonte = 'MIGRACAO_V3'`

**Índices:** `ix_mov_bovino`; `ix_mov_destino`; `ix_mov_origem`; `ix_mov_lote`

**Triggers (6):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_movimentacoes_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_fonte_movimentacoes` | BEFORE INSERT | Fonte de dados inválida |
| `tr_imutavel_movimentacoes` | BEFORE UPDATE | Movimentação é imutável: registre um estorno |
| `tr_mov_aplicar` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_mov_validar` | BEFORE INSERT | Somente bovino ativo e vivo pode ser movimentado / O pasto de origem não corresponde à posição atual do animal / Pasto de destino inexistente ou inativo / Capacidade do pasto de destino excedida / Somente a última movimentação do animal pode ser estornada / A data da movimentação não pode ser posterior à data atual / O estorno deve devolver o animal exatamente à posição anterior |
| `tr_proibir_delete_movimentacoes` | BEFORE DELETE | Exclusão definitiva proibida: estorne a movimentação |

### `notificacoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 2 FK(s) composta(s) (mesma fazenda) |
| `chave` | TEXT | sim |  |  |
| `tipo` | TEXT | sim |  |  |
| `natureza` | TEXT | sim |  |  |
| `prioridade` | TEXT | sim |  |  |
| `titulo` | TEXT | sim |  |  |
| `mensagem` | TEXT | sim |  |  |
| `link` | TEXT | sim |  |  |
| `entidade` | TEXT | não |  |  |
| `registro_id` | TEXT | não |  |  |
| `permissao` | TEXT | não |  | FK → `permissoes.codigo` |
| `destinatario_id` | TEXT | não |  | FK → `usuarios.id` |
| `autor_id` | TEXT | não |  | FK → `usuarios.id` |
| `criada_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizada_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `resolvida_em` | TEXT | não |  |  |

**Unicidade:** `(fazenda_id, chave)` — somente onde `resolvida_em IS NULL`; `(fazenda_id, id)`

**Restrições CHECK:**

- `length(chave) BETWEEN 1 AND 200`
- `tipo IN ('VACINACAO_ATRASADA','VACINACAO_PROXIMA','ALOCACAO_PENDENTE', 'PASTO_LOTADO','PASTO_QUASE_LOTADO','ATIVIDADE_ATRASADA','ATIVIDADE_VENCENDO', 'ATIVIDADE_ATRIBUIDA','BOVINO_MORTE','BOVINO_VENDA','CONVITE_PENDENTE','CONVITE_EXPIRADO', 'PERMISSOES_ALTERADAS','MOVIMENTACAO_CONCLUIDA')`
- `natureza IN ('PENDENCIA','EVENTO')`
- `prioridade IN ('ALTA','MEDIA','INFORMATIVA')`
- `length(trim(titulo)) > 0`
- `length(trim(mensagem)) > 0`
- `link GLOB '/*'`
- `permissao IS NOT NULL OR destinatario_id IS NOT NULL`
- `natureza = 'PENDENCIA' OR resolvida_em IS NULL`

**Índices:** `ux_notificacoes_aberta` (único); `ix_notificacoes_fazenda`

**Triggers (2):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_notificacoes_identidade` | BEFORE UPDATE | Notificação resolvida ou identidade da notificação é imutável |
| `tr_proibir_delete_notificacoes` | BEFORE DELETE | Exclusão definitiva proibida: notificações são resolvidas, não apagadas |

### `notificacoes_leituras`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `notificacao_id` | TEXT | sim |  | PK; FK → `notificacoes.id` |
| `usuario_id` | TEXT | sim |  | PK; FK → `usuarios.id` |
| `lida_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |

**Índices:** `ix_notificacoes_leituras_usuario`

**Triggers (2):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_notificacoes_leituras_imutavel` | BEFORE UPDATE | Leitura de notificação é imutável |
| `tr_proibir_delete_notif_leitura` | BEFORE DELETE | Exclusão definitiva proibida |

### `pastos`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 3 FK(s) composta(s) (mesma fazenda) |
| `nome` | TEXT | sim |  |  |
| `tipo` | TEXT | não |  |  |
| `capacidade` | INTEGER | sim |  |  |
| `area_ha` | REAL | não |  |  |
| `observacoes` | TEXT | não |  |  |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, nome)` — somente onde `ativo = 1`; `(fazenda_id, id)`

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `length(trim(nome)) > 0`
- `tipo IN ('Próprio','Alugado')`
- `capacidade > 0`
- `area_ha IS NULL OR area_ha > 0`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Índices:** `ux_pastos_nome_ativo` (único)

**Triggers (9):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_pastos_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_pastos_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_pastos` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_pastos` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_pasto_ativo` | AFTER UPDATE OF ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_pasto_insert` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_pastos_capacidade_minima` | BEFORE UPDATE OF CAPACIDADE | A capacidade não pode ser menor que a quantidade de animais alocados |
| `tr_pastos_inativar_ocupado` | BEFORE UPDATE OF ATIVO | O pasto possui animais alocados; transfira-os antes de inativar |
| `tr_proibir_delete_pastos` | BEFORE DELETE | Exclusão definitiva proibida: inative o pasto |

### `perfil_permissoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `perfil` | TEXT | sim |  | PK; FK → `perfis.codigo` |
| `permissao` | TEXT | sim |  | PK; FK → `permissoes.codigo` |

### `perfis`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `codigo` | TEXT | sim |  | PK |
| `nome` | TEXT | sim |  |  |

**Restrições CHECK:**

- `codigo IN ('gerente','funcionario')`

**Triggers (1):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_proibir_delete_perfis` | BEFORE DELETE | Exclusão definitiva proibida |

### `permissoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `codigo` | TEXT | sim |  | PK |
| `modulo` | TEXT | sim |  |  |
| `ordem` | INTEGER | sim |  |  |
| `descricao` | TEXT | sim |  |  |
| `delegavel` | INTEGER | sim | 1 |  |

**Restrições CHECK:**

- `codigo GLOB '[a-z]*.[a-z]*'`
- `delegavel IN (0,1)`

**Triggers (1):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_proibir_delete_permissoes` | BEFORE DELETE | Exclusão definitiva proibida |

### `retificacoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 3 FK(s) composta(s) (mesma fazenda) |
| `entidade` | TEXT | sim |  |  |
| `registro_id` | TEXT | sim |  | FK → `bovinos.id` |
| `campo` | TEXT | sim |  |  |
| `valor_anterior` | TEXT | sim |  |  |
| `valor_novo` | TEXT | sim |  |  |
| `motivo` | TEXT | sim |  |  |
| `solicitado_por` | TEXT | sim |  | FK → `usuarios.id` |
| `autorizado_por` | TEXT | sim |  | FK → `usuarios.id` |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `aplicada_em` | TEXT | não |  |  |

**Restrições CHECK:**

- `entidade IN ('bovinos')`
- `campo IN ('condicao','identificacao')`
- `length(trim(motivo)) >= 10`
- `valor_anterior <> valor_novo`

**Índices:** `ix_retificacoes_registro`

**Triggers (4):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_retificacoes_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_retificacoes` | BEFORE DELETE | Exclusão definitiva proibida |
| `tr_retificacoes_imutavel` | BEFORE UPDATE | Retificação é imutável |
| `tr_retificacoes_validar` | BEFORE INSERT | Retificação deve ser autorizada por gerente ativo da mesma fazenda / Valor anterior da retificação não confere com o registro atual / Condição de destino inválida |

### `schema_versao`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `versao` | INTEGER | sim |  | PK |
| `descricao` | TEXT | sim |  |  |
| `aplicada_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |

### `sessoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `token_hash` | TEXT | sim |  | PK |
| `usuario_id` | TEXT | sim |  | FK → `usuarios.id` |
| `criada_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `expira_em` | TEXT | sim |  |  |
| `revogada_em` | TEXT | não |  |  |
| `motivo_revogacao` | TEXT | não |  |  |

**Restrições CHECK:**

- `length(token_hash) = 64`
- `motivo_revogacao IN ('LOGOUT','USUARIO_INATIVADO','SENHA_ALTERADA','ADMINISTRATIVO','PERMISSOES_ALTERADAS')`
- `(revogada_em IS NULL) = (motivo_revogacao IS NULL)`

**Índices:** `ix_sessoes_usuario`; `ix_sessoes_expira`

### `tipos_vacina`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 3 FK(s) composta(s) (mesma fazenda) |
| `nome` | TEXT | sim |  |  |
| `sexo_indicado` | TEXT | não |  |  |
| `idade_indicada` | TEXT | não |  |  |
| `idade_minima_meses` | INTEGER | não |  |  |
| `idade_maxima_meses` | INTEGER | não |  |  |
| `intervalo_reforco_dias` | INTEGER | não |  |  |
| `intervalo_minimo_dias` | INTEGER | não |  |  |
| `dose_unica` | INTEGER | sim | 0 |  |
| `observacoes` | TEXT | não |  |  |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, nome)` — somente onde `ativo = 1`; `(fazenda_id, id)`

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `length(trim(nome)) > 0`
- `sexo_indicado IN ('Fêmea','Macho','Ambos')`
- `idade_minima_meses IS NULL OR idade_minima_meses >= 0`
- `idade_maxima_meses IS NULL OR idade_maxima_meses >= 0`
- `intervalo_reforco_dias IS NULL OR intervalo_reforco_dias > 0`
- `intervalo_minimo_dias IS NULL OR intervalo_minimo_dias > 0`
- `dose_unica IN (0,1)`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `idade_minima_meses IS NULL OR idade_maxima_meses IS NULL OR idade_minima_meses <= idade_maxima_meses`
- `dose_unica = 0 OR intervalo_reforco_dias IS NULL`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Índices:** `ux_tipos_vacina_nome_ativo` (único)

**Triggers (7):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_tipos_vacina_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_tipos_vacina_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_tipos_vacina` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_tipos_vacina` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_tipo_vacina_ativo` | AFTER UPDATE OF ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_tipo_vacina_insert` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_tipos_vacina` | BEFORE DELETE | Exclusão definitiva proibida: inative o tipo de vacina |

### `usuarios`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 3 FK(s) composta(s) (mesma fazenda) |
| `email` | TEXT | sim |  |  |
| `nome` | TEXT | sim |  |  |
| `senha_hash` | TEXT | sim |  |  |
| `perfil` | TEXT | sim |  | FK → `perfis.codigo` |
| `ultimo_login_em` | TEXT | não |  |  |
| `ativo` | INTEGER | sim | 1 |  |
| `inativado_em` | TEXT | não |  |  |
| `inativado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_inativacao` | TEXT | não |  |  |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(fazenda_id, id)`; `(email)`

**Restrições CHECK:**

- `length(id) BETWEEN 1 AND 64`
- `email = lower(trim(email)) AND email LIKE '%_@_%'`
- `length(trim(nome)) > 0`
- `instr(senha_hash, ':') > 0`
- `ativo IN (0,1)`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `(ativo = 1 AND inativado_em IS NULL) OR (ativo = 0 AND inativado_em IS NOT NULL AND coalesce(length(trim(motivo_inativacao)), 0) > 0)`

**Índices:** `ix_usuarios_fazenda`

**Triggers (8):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_usuarios_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_usuarios_upd` | AFTER UPDATE OF EMAIL, NOME, PERFIL, ATIVO, SENHA_HASH | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_usuarios` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_usuarios` | BEFORE INSERT | Fonte de dados inválida |
| `tr_proibir_delete_usuarios` | BEFORE DELETE | Exclusão definitiva proibida: inative o usuário |
| `tr_usuarios_reativar_exige_acesso` | BEFORE UPDATE OF ATIVO | Conceda o acesso ao sistema pelo cadastro do funcionário |
| `tr_usuarios_revogar_sessoes` | AFTER UPDATE OF ATIVO | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_usuarios_ultimo_gerente` | BEFORE UPDATE OF ATIVO, PERFIL | A fazenda precisa de ao menos um gerente ativo |

### `vacinacoes`

| Campo | Tipo | Obrigatório | Padrão | Chave |
|---|---|---|---|---|
| `id` | TEXT | sim |  | PK |
| `fazenda_id` | TEXT | sim |  | FK → `fazendas.id`; parte de 8 FK(s) composta(s) (mesma fazenda) |
| `bovino_id` | TEXT | sim |  | FK → `bovinos.id` |
| `tipo_vacina_id` | TEXT | sim |  | FK → `tipos_vacina.id` |
| `status` | TEXT | sim |  |  |
| `data_prevista` | TEXT | não |  |  |
| `data_aplicacao` | TEXT | não |  |  |
| `numero_dose` | INTEGER | não |  |  |
| `dose` | TEXT | não |  |  |
| `lote_produto` | TEXT | não |  |  |
| `observacoes` | TEXT | não |  |  |
| `agendado_por` | TEXT | não |  | FK → `usuarios.id` |
| `aplicado_por` | TEXT | não |  | FK → `usuarios.id` |
| `cancelado_em` | TEXT | não |  |  |
| `cancelado_por` | TEXT | não |  | FK → `usuarios.id` |
| `motivo_cancelamento` | TEXT | não |  |  |
| `retifica_vacinacao_id` | TEXT | não |  | FK → `vacinacoes.id` |
| `fonte` | TEXT | sim | 'SISTEMA' |  |
| `criado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `criado_por` | TEXT | não |  | FK → `usuarios.id` |
| `atualizado_em` | TEXT | sim | strftime('%Y-%m-%dT%H:%M:%SZ','now') |  |
| `atualizado_por` | TEXT | não |  | FK → `usuarios.id` |

**Unicidade:** `(bovino_id, tipo_vacina_id)` — somente onde `status = 'PENDENTE'`; `(fazenda_id, id)`; `(retifica_vacinacao_id)`

**Restrições CHECK:**

- `status IN ('PENDENTE','APLICADA','CANCELADA','ANULADA')`
- `data_prevista IS NULL OR date(data_prevista) IS data_prevista`
- `data_aplicacao IS NULL OR date(data_aplicacao) IS data_aplicacao`
- `numero_dose IS NULL OR numero_dose >= 1`
- `fonte IN ('SISTEMA','MIGRACAO_V3')`
- `status <> 'PENDENTE' OR data_prevista IS NOT NULL`
- `status NOT IN ('APLICADA','ANULADA') OR data_aplicacao IS NOT NULL OR fonte = 'MIGRACAO_V3'`
- `status IN ('APLICADA','ANULADA') OR data_aplicacao IS NULL`
- `(status IN ('CANCELADA','ANULADA')) = (cancelado_em IS NOT NULL AND coalesce(length(trim(motivo_cancelamento)), 0) > 0)`

**Índices:** `ux_vacinacao_pendente` (único); `ix_vacinacoes_bovino`; `ix_vacinacoes_agenda`

**Triggers (9):**

| Trigger | Momento / evento | Mensagem de bloqueio |
|---|---|---|
| `tr_aud_vacinacoes_ins` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_aud_vacinacoes_upd` | AFTER UPDATE | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_chave_fixa_vacinacoes` | BEFORE UPDATE OF ID, FAZENDA_ID | Identificador e fazenda são imutáveis |
| `tr_fonte_vacinacoes` | BEFORE INSERT | Fonte de dados inválida |
| `tr_hist_vacinacao_insert` | AFTER INSERT | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_hist_vacinacao_status` | AFTER UPDATE OF STATUS | (efeito: grava histórico/auditoria ou ajusta estado) |
| `tr_proibir_delete_vacinacoes` | BEFORE DELETE | Exclusão definitiva proibida: cancele o agendamento ou anule a aplicação |
| `tr_vacinacoes_transicao` | BEFORE UPDATE | Animal, vacina, origem e autoria da vacinação são imutáveis / Transição de status de vacinação não permitida / Aplicação registrada não pode ser editada; anule e lance uma retificação / Data de aplicação futura / Somente bovino ativo e vivo pode receber aplicação / Informe o usuário responsável pela alteração |
| `tr_vacinacoes_validar_insert` | BEFORE INSERT | Nova vacinação deve ser PENDENTE (agendamento) ou APLICADA / Somente bovino ativo e vivo pode ser vacinado / Tipo de vacina inativo / Data de aplicação futura / Existe agendamento pendente para esta vacina; registre a aplicação nele / A retificação deve referenciar uma aplicação ANULADA do mesmo animal e vacina / Informe o usuário responsável |
