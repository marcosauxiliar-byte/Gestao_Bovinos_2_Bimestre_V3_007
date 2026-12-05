# Gestão de Bovinos V4 — Etapa 1: backup, controle de versão e modelagem

> Status: **PROPOSTA**. Nada desta etapa está ligado ao `backend/server.py` nem ao frontend.
> A V3 continua funcionando exatamente como antes.

## 1. Backup e controle de versão

| Item | Situação |
|---|---|
| Backup completo | `C:\Users\usuario\Downloads\Backups_Gestao_Bovinos\V3_antes_da_V4_20261202_152842\` |
| Conteúdo | cópia integral da pasta, `Gestao_Bovinos_2_Bimestre_V3.zip` e `MANIFESTO_SHA256.txt` (30 arquivos, conferidos byte a byte) |
| Banco de dados | **nenhum `dados.sqlite3` existe no projeto nem nas pastas vizinhas**. A V3 cria o banco ao iniciar o servidor. Se existir um banco em outra máquina ou pasta, ele deve ser copiado para um local de trabalho antes da migração. |
| Git | repositório local inicializado (`main`), **sem commits** |
| `.gitignore` | ignora `node_modules`, builds, `*.sqlite3` (e journal/WAL), saídas da migração, `.env`, chaves, backups e arquivos de editor |

## 2. Estrutura atual do banco (V3)

```sql
users(email PK, nome, farm, role, pw)
sessions(token PK, email, expires)
invites(code PK, email, farm, expires)
records(farm, kind, id, data JSON, PK(farm, kind, id))
```

O `kind` assume os valores `config`, `pastos`, `vacinas`, `bovinos`, `vacinacoes`, `manejo`, `tarefas` e `historico`.
Os vínculos são feitos por **nome** (`bovino.pasto = nome do pasto` e `vacinacao.vacina = nome da vacina`) e pela identificação do animal (o `id` do bovino é o próprio brinco).
Não existem chaves estrangeiras, tipos, restrições nem índices além das chaves primárias.

## 3. Estrutura relacional proposta

Arquivos:
- `backend/v4/schema_tabelas.sql`: 22 tabelas, chaves, `CHECK` e índices.
- `backend/v4/schema_regras.sql`: 103 triggers de integridade, histórico e auditoria.

### 3.1 Princípios

1. **Isolamento por fazenda no próprio banco.** Toda tabela operacional tem `fazenda_id` e **chaves estrangeiras compostas** `(fazenda_id, id)`. Um bovino da fazenda A não consegue apontar para um pasto da fazenda B, mesmo que a aplicação erre.
2. **Vínculos por ID, nunca por nome.** Renomear um pasto ou uma vacina não quebra nenhum vínculo.
3. **Nenhum `DELETE`.** Um trigger `BEFORE DELETE` aborta a operação em todas as tabelas operacionais.
4. **Três estados independentes do bovino:**
   - `ativo`: situação **cadastral**. Vale 1 para cadastro válido e 0 para cadastro inativado (por exemplo, um lançamento em duplicidade).
   - `condicao`: condição do **animal**: `VIVO`, `VENDIDO` ou `MORTO`.
   - `situacao_alocacao`: coluna **gerada** (não pode ser gravada diretamente) com os valores `ALOCADO`, `PENDENTE` ou `NAO_SE_APLICA`.
5. **Eventos são imutáveis.** Movimentações são corrigidas por estorno; vacinações por cancelamento ou anulação seguida de retificação; manejos por anulação seguida de retificação.
6. **Auditoria e histórico gerados pelo banco.** Funcionam independentemente da aplicação lembrar de registrá-los.
7. **Datas:** `AAAA-MM-DD` validadas com `date()`. Instantes em UTC ISO-8601. A regra de "hoje" usa o horário de Brasília (`date('now','-3 hours')`).

### 3.2 Entidades e relacionamentos

```mermaid
erDiagram
  FAZENDAS ||--o{ USUARIOS : possui
  FAZENDAS ||--o{ PASTOS : possui
  FAZENDAS ||--o{ BOVINOS : possui
  FAZENDAS ||--o{ TIPOS_VACINA : possui
  FAZENDAS ||--o{ MEDICAMENTOS : possui
  FAZENDAS ||--o{ CONVITES : emite
  PERFIS ||--o{ USUARIOS : define
  PERFIS ||--o{ PERFIL_PERMISSOES : concede
  PERMISSOES ||--o{ PERFIL_PERMISSOES : compoe
  USUARIOS ||--o{ SESSOES : abre
  PASTOS |o--o{ BOVINOS : "abriga (pasto_id NULL = pendente)"
  BOVINOS ||--o{ MOVIMENTACOES : sofre
  PASTOS |o--o{ MOVIMENTACOES : "origem/destino"
  MOVIMENTACOES |o--o| MOVIMENTACOES : estorna
  BOVINOS ||--o{ VACINACOES : recebe
  TIPOS_VACINA ||--o{ VACINACOES : classifica
  VACINACOES |o--o| VACINACOES : retifica
  BOVINOS ||--o{ MANEJOS : recebe
  MEDICAMENTOS |o--o{ MANEJOS : "usado em"
  MANEJOS |o--o| MANEJOS : retifica
  USUARIOS ||--o{ ATIVIDADES : "responsável"
  BOVINOS |o--o{ ATIVIDADES : "refere-se"
  BOVINOS ||--o{ RETIFICACOES : "corrigido por"
  BOVINOS |o--o{ HISTORICO : "linha do tempo"
  FAZENDAS ||--o{ AUDITORIA : registra
```

| Entidade avaliada | Tabela(s) | Decisão |
|---|---|---|
| Fazendas | `fazendas` | unidade de isolamento; `ativo` para encerramento |
| Usuários | `usuarios` | um usuário pertence a uma fazenda, como na V3; e-mail único; inativação revoga as sessões |
| Permissões | `perfis`, `permissoes`, `perfil_permissoes` | RBAC; o funcionário recebe **as mesmas permissões que já tem na V3** |
| Sessões | `sessoes` | token guardado como hash SHA-256; revogação em vez de exclusão |
| Convites | `convites` | marcados como usados ou cancelados; a V3 apagava o convite ao usar |
| Bovinos | `bovinos` | brinco em `identificacao` (único por fazenda); `id` técnico |
| Pastos | `pastos` | capacidade obrigatória; nome único entre os **ativos** |
| Movimentações | `movimentacoes` | **nova**; a única forma de alterar o `pasto_id` |
| Tipos de vacina | `tipos_vacina` | mantém a "idade indicada" em texto livre da V3 e acrescenta campos estruturados (meses e intervalo de reforço) |
| Vacinações | `vacinacoes` | máquina de estados: PENDENTE, APLICADA, CANCELADA e ANULADA |
| Manejo | `manejos` | pode referenciar um medicamento; só aceita anulação |
| Medicamentos | `medicamentos` | **novo** cadastro, com carência de carne e de leite |
| Atividades | `atividades` | são as "tarefas" da V3, com cancelamento motivado |
| Histórico | `historico` | linha do tempo de negócio, gerada por triggers e imutável |
| Auditoria | `auditoria` | antes e depois de cada alteração, em JSON; imutável; nunca guarda hash de senha |
| (apoio) Retificações | `retificacoes` | autorização prévia de gerente para correções extraordinárias |
| (apoio) Migração | `migracao_execucoes`, `legado_registros_v3`, `migracao_inconsistencias` | rastreabilidade completa da migração |

## 4. Dicionário de dados

**Colunas de controle**, presentes nos cadastros (`fazendas`, `usuarios`, `pastos`, `bovinos`, `tipos_vacina`, `medicamentos`):

| Coluna | Tipo | Regra |
|---|---|---|
| `ativo` | INTEGER 0/1 | situação cadastral (padrão 1) |
| `inativado_em` | TEXT (instante) | obrigatório se `ativo=0`; nulo se `ativo=1` |
| `inativado_por` | TEXT → usuarios | quem inativou |
| `motivo_inativacao` | TEXT | **obrigatório** se `ativo=0` |
| `fonte` | TEXT | `SISTEMA` ou `MIGRACAO_V3`; a aplicação só pode gravar `SISTEMA` |
| `criado_em` / `criado_por` | TEXT | criação |
| `atualizado_em` / `atualizado_por` | TEXT | a aplicação deve preencher em toda escrita (é o que a auditoria registra) |

### fazendas
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | TEXT PK | não | id da V3 (`farm`) é preservado |
| nome | TEXT | não | nome da propriedade |

### perfis / permissoes / perfil_permissoes
| Tabela | Colunas | Descrição |
|---|---|---|
| perfis | codigo PK (`gerente`, `funcionario`), nome | perfis fixos |
| permissoes | codigo PK (`modulo.acao`), descricao | 20 permissões semeadas |
| perfil_permissoes | perfil, permissao (PK composta) | concessões |

### usuarios
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | TEXT PK | não | UUID |
| fazenda_id | TEXT FK | não | fazenda do usuário |
| email | TEXT UNIQUE NOCASE | não | minúsculo, sem espaços |
| nome | TEXT | não | |
| senha_hash | TEXT | não | `salt:pbkdf2` (o formato da V3 é preservado, então as senhas continuam válidas) |
| perfil | TEXT FK perfis | não | |
| ultimo_login_em | TEXT | sim | |

### sessoes
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| token_hash | TEXT PK (64) | não | SHA-256 do token |
| usuario_id | TEXT FK | não | |
| criada_em, expira_em | TEXT | não | |
| revogada_em, motivo_revogacao | TEXT | sim | `LOGOUT`, `USUARIO_INATIVADO`, `SENHA_ALTERADA` ou `ADMINISTRATIVO` (os dois campos são preenchidos juntos) |

### convites
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | TEXT PK | não | |
| fazenda_id | TEXT FK | não | |
| codigo_hash | TEXT UNIQUE (64) | não | SHA-256 do código |
| email | TEXT NOCASE | não | destinatário |
| perfil | TEXT FK | não | padrão `funcionario` |
| criado_por, criado_em, expira_em | TEXT | | |
| usado_em/usado_por, cancelado_em/cancelado_por | TEXT | sim | os dois estados são mutuamente exclusivos |

### pastos
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | TEXT PK | não | id da V3 preservado |
| fazenda_id | TEXT FK | não | |
| nome | TEXT NOCASE | não | único por fazenda entre os ativos |
| tipo | TEXT | sim | `Próprio` ou `Alugado` |
| capacidade | INTEGER | não | maior que 0; não pode ficar abaixo da ocupação atual |
| area_ha | REAL | sim | maior que 0 |
| observacoes | TEXT | sim | |

### bovinos
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | TEXT PK | não | UUID técnico |
| fazenda_id | TEXT FK | não | |
| identificacao | TEXT NOCASE | não | brinco ou código visível; único por fazenda; só muda por retificação |
| marca, raca | TEXT | sim* | *obrigatórios no cadastro novo (trigger) |
| sexo | TEXT | sim* | `Fêmea` ou `Macho` |
| data_nascimento | TEXT (data) | sim* | não pode ser futura |
| peso_kg | REAL | sim* | maior que 0 e **aceita casas decimais** |
| pasto_id | TEXT FK composta | **sim** | **NULL no cadastro (Regra 1)**; só muda por movimentação |
| condicao | TEXT | não | `VIVO`, `VENDIDO` ou `MORTO` |
| data_baixa, motivo_baixa | TEXT | sim | obrigatórios na venda ou morte (exceto legado V3) |
| situacao_alocacao | TEXT **gerada** | — | `ALOCADO`, `PENDENTE` ou `NAO_SE_APLICA` |

### movimentacoes
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| id | TEXT PK | não | |
| fazenda_id, bovino_id | TEXT FK composta | não | |
| tipo | TEXT | não | `ALOCACAO`, `TRANSFERENCIA`, `SAIDA`, `ESTORNO` ou `MIGRACAO` |
| pasto_origem_id / pasto_destino_id | TEXT FK composta | sim | coerentes com o tipo (CHECK) |
| lote_id | TEXT | sim | agrupa uma movimentação coletiva |
| motivo | TEXT | sim | obrigatório no estorno |
| movimentacao_estornada_id | TEXT UNIQUE FK | sim | só no ESTORNO; cada movimentação pode ser estornada uma única vez |
| ocorrido_em, registrado_por | TEXT | não* | *`registrado_por` só pode ser nulo em registro legado |

### tipos_vacina
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| nome | TEXT NOCASE | não | único entre os ativos |
| sexo_indicado | TEXT | sim | `Fêmea`, `Macho` ou `Ambos` |
| idade_indicada | TEXT | sim | texto livre (V3) |
| idade_minima_meses, idade_maxima_meses | INTEGER | sim | mínimo menor ou igual ao máximo |
| intervalo_reforco_dias | INTEGER | sim | maior que 0 (prepara o calendário sanitário futuro) |

### vacinacoes
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| bovino_id, tipo_vacina_id | TEXT FK composta | não | imutáveis |
| status | TEXT | não | PENDENTE, APLICADA, CANCELADA ou ANULADA |
| data_prevista | TEXT (data) | sim | obrigatória se PENDENTE |
| data_aplicacao | TEXT (data) | sim | obrigatória se APLICADA ou ANULADA; não pode ser futura |
| dose, lote_produto, observacoes | TEXT | sim | |
| agendado_por, aplicado_por | TEXT FK | sim | |
| cancelado_em/por, motivo_cancelamento | TEXT | sim | obrigatórios em CANCELADA e ANULADA |
| retifica_vacinacao_id | TEXT UNIQUE FK | sim | aponta para a aplicação ANULADA que este registro corrige |
| índice único parcial | | | um único PENDENTE por animal e vacina |

### medicamentos
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| nome | TEXT NOCASE | não | único entre os ativos |
| principio_ativo, apresentacao, observacoes | TEXT | sim | |
| unidade_dose | TEXT | sim | `mL`, `mg`, `g`, `UI`, `dose`, `comprimido` ou `outro` |
| carencia_carne_dias, carencia_leite_dias | INTEGER | sim | maiores ou iguais a 0 |

### manejos
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| bovino_id | TEXT FK composta | não | |
| categoria | TEXT | não | as 6 categorias da V3 |
| descricao | TEXT | não | |
| data_manejo | TEXT (data) | não | não pode ser futura |
| medicamento_id, dose, unidade_dose, via_aplicacao | | sim | o medicamento precisa estar ativo |
| status | TEXT | não | `REGISTRADO` ou `ANULADO` (anulação exige data, autor e motivo) |
| retifica_manejo_id | TEXT UNIQUE FK | sim | |
| registrado_por, responsavel_email | TEXT | | o e-mail guarda o instantâneo do legado |

### atividades
| Coluna | Tipo | Nulo | Descrição |
|---|---|---|---|
| descricao | TEXT | não | |
| responsavel_id | TEXT FK composta | não* | *nulo só no legado; precisa estar ativo |
| responsavel_email | TEXT | sim | instantâneo do legado |
| prazo | TEXT (data) | sim | |
| bovino_id, pasto_id | TEXT FK | sim | vínculo opcional |
| status | TEXT | não | `PENDENTE`, `CONCLUIDA` ou `CANCELADA` (estados finais imutáveis) |

### retificacoes
| Coluna | Descrição |
|---|---|
| entidade, registro_id, campo | hoje: `bovinos` e `condicao` ou `identificacao` |
| valor_anterior, valor_novo | o valor anterior precisa conferir com o registro atual |
| motivo | mínimo de 10 caracteres |
| solicitado_por, autorizado_por | o autorizador precisa ser **gerente ativo** da mesma fazenda |
| aplicada_em | preenchido pelo trigger; cada autorização vale **uma única vez** |

### historico / auditoria
| Tabela | Colunas principais |
|---|---|
| historico | fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email, referencia_legada, ocorrido_em |
| auditoria | id autoincremental, fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores (JSON), dados_novos (JSON), ip, ocorrido_em |

### Tabelas de migração
| Tabela | Conteúdo |
|---|---|
| migracao_execucoes | id, horários, caminho e **SHA-256 da origem**, versão do script, resultado |
| legado_registros_v3 | **cada linha da V3** (JSON original, sem hash de senha), o destino que recebeu e a situação (`MIGRADO`, `MIGRADO_COM_AJUSTE`, `MIGRADO_INATIVO` ou `PRESERVADO_SOMENTE_LEGADO`) |
| migracao_inconsistencias | severidade (`ERRO`, `ALERTA` ou `INFO`), código, registro de origem, descrição e ação tomada |

## 5. Regras de integridade (resumo)

| Regra | Onde é garantida |
|---|---|
| **Regra 1:** bovino novo com `pasto_id` NULL, ativo e VIVO | trigger `tr_bovinos_cadastro_inicial` |
| Pasto só muda por movimentação | trigger `tr_bovinos_pasto_somente_por_movimentacao` (a edição direta é recusada) |
| Alocação individual ou coletiva | uma linha por animal com `lote_id` em comum, dentro de uma transação: se um animal falha, todo o lote é desfeito |
| Capacidade do pasto | trigger `tr_mov_validar` e bloqueio de redução abaixo da ocupação |
| Primeira alocação no histórico | `tr_mov_aplicar` grava `PRIMEIRA_ALOCACAO` |
| Origem coerente, destino ativo, animal ativo e vivo | `tr_mov_validar` |
| Só animal vivo e ativo ocupa pasto | `CHECK` em `bovinos` (venda e morte exigem SAIDA antes) |
| **Regra 2:** nenhuma exclusão | 19 triggers `BEFORE DELETE` |
| Inativação exige data e motivo | `CHECK` (com `coalesce`; corrigido durante os testes) |
| Pasto ocupado não inativa | `tr_pastos_inativar_ocupado` |
| Morto não volta por edição comum | `tr_bovinos_morto_irreversivel` + `retificacoes` |
| Inativação cadastral ≠ condição | colunas independentes (`ativo` e `condicao`) |
| Item inativo não entra em vínculo novo | triggers de vacinação, manejo, movimentação e atividade |
| Último gerente não pode ser inativado | `tr_usuarios_ultimo_gerente` |
| Usuário inativado perde as sessões | `tr_usuarios_revogar_sessoes` |
| Registro legado não pode ser forjado | triggers `tr_fonte_*` |
| Isolamento entre fazendas | FKs compostas e `id`/`fazenda_id` imutáveis |

## 6. Estratégia de migração

Script: `backend/v4/migrar_v3_para_v4.py` (somente biblioteca padrão).

```
python backend/v4/migrar_v3_para_v4.py --origem <copia>/dados.sqlite3 --destino migracao_saida/dados_v4.sqlite3
```

1. **Pré-condições.** Parar o servidor V3, fazer backup do `dados.sqlite3` e calcular o SHA-256.
2. **Leitura segura.** A origem é aberta com `mode=ro` e copiada para a memória pela API de backup do SQLite. O script confere se é um banco da V3 e roda `integrity_check`.
3. **Carga.** Cria `schema_tabelas.sql` em um arquivo `.em_andamento` e carrega, em uma única transação: fazendas, usuários, sessões, convites, pastos, tipos de vacina, bovinos (com uma movimentação `MIGRACAO` para cada posição herdada), vacinações, manejos, atividades e histórico.
4. **Conversão de nome para ID.** Pastos e vacinas são resolvidos pelo nome normalizado (sem diferença de maiúsculas e espaços). Os duplicados entram como **inativos** e os vínculos apontam para o registro canônico.
5. **Inconsistências.** Nada é descartado. Cada ocorrência vira uma linha em `migracao_inconsistencias` com a ação tomada:
   - pasto inexistente: o animal fica **pendente de alocação** e o nome original vai para o legado;
   - animal vendido ou morto ainda ocupando pasto: a vaga é liberada e a última posição fica registrada;
   - animal ou vacina referenciados mas não cadastrados: é criado um registro **inativo** marcado, para não perder o histórico;
   - situação, sexo ou peso inválidos: o campo fica em branco ou o cadastro fica inativo para revisão, com o valor original guardado no legado;
   - agendamentos pendentes duplicados: o primeiro é mantido e os demais ficam **CANCELADOS** com motivo;
   - JSON ilegível, data impossível ou `kind` desconhecido: o registro é preservado só no legado, com status `ERRO`;
   - pasto acima da capacidade: apenas alerta (nenhum animal é retirado).
6. **Regras.** Só depois da carga aplica `schema_regras.sql`, que passa a valer para todo dado novo.
7. **Validação automática.** Se qualquer item falhar, a migração aborta:
   - `integrity_check` e `foreign_key_check`;
   - **linhas da origem igual a linhas no legado**;
   - nenhum animal alocado sem movimentação;
   - nenhum animal fora do rebanho ocupando pasto;
   - nenhum vínculo entre fazendas diferentes.
8. **Publicação.** Renomeia o `.em_andamento` para o nome final e grava os relatórios `.relatorio_migracao.json` e `.relatorio_migracao.md`.
9. **Revisão humana.** O gerente revisa as linhas `ERRO` e `ALERTA` antes da virada.

## 7. Estratégia de rollback

| Momento | Como voltar |
|---|---|
| Durante a migração | automático: qualquer exceção apaga o `.em_andamento`; a origem nunca foi aberta para escrita |
| Após a migração, antes da virada | descartar o arquivo V4; a V3 continua funcionando |
| Após a virada para a V4 | parar a V4, restaurar o código a partir do backup (ou do Git) e apontar `DB_PATH` para o `dados.sqlite3` original, conferindo o SHA-256 registrado em `migracao_execucoes`. **Atenção:** o que foi lançado na V4 depois da virada não volta automaticamente para a V3 (ver riscos). |

Recomendações:
- fazer a virada fora do horário de uso;
- congelar os lançamentos na V3 durante a migração;
- manter a V3 e o banco original sem alteração por pelo menos 30 dias.

## 8. Riscos identificados

1. **Não existe banco real disponível.** A migração foi validada com dados sintéticos e com um banco gerado pela própria V3. É preciso rodar a migração sobre uma **cópia** do banco real antes de autorizar a definitiva.
2. **Rollback após a virada perde lançamentos feitos na V4.** Mitigação: janela curta de validação ou, se necessário, um exportador V4→V3 (não implementado).
3. **Regras no banco exigem disciplina da aplicação.** O backend V4 precisa preencher `criado_por`/`atualizado_por` e inserir movimentações em vez de alterar `pasto_id`.
4. **Datas do histórico da V3 sem fuso definido.** Foram migradas como horário local, e os novos eventos usam UTC. A interface deve converter as datas para exibição.
5. **`NOCASE` do SQLite só ignora maiúsculas em letras ASCII.** "Ébano" e "ébano" são tratados como nomes diferentes. A normalização feita pela aplicação deve cobrir esse caso.
6. **Primeira alocação de animal com pasto inexistente.** Esses animais ficam pendentes, e a próxima alocação é registrada como `PRIMEIRA_ALOCACAO`, embora tenham estado alocados na V3. O histórico antigo continua disponível.
7. **Data de conclusão das tarefas e data de baixa não existem na V3.** Ficam com o instante da migração ou nulas (marcadas como legado).
8. **Decisões de negócio pendentes:**
   - o funcionário continua podendo registrar venda ou morte (como na V3)?
   - a reversão de VENDIDO deve exigir retificação, como já acontece com MORTO?
   - a V3 recusa aplicar uma vacina já aplicada sem novo agendamento: essa regra fica na camada de serviço?

## 9. Testes executados

| Teste | Resultado |
|---|---|
| Compilação do schema em SQLite 3.53.4 (22 tabelas mais a interna `sqlite_sequence`, 57 índices e 103 triggers; `foreign_key_check` vazio) | ok |
| `backend/v4/testes/test_regras_v4.py`: 28 testes de regras (Regra 1, movimentação, capacidade em lote, estorno, isolamento, proibição de exclusão, morto e retificação, vacinação, manejo, atividade, usuários) | ok |
| `backend/v4/testes/test_migracao_v3_v4.py`: 11 testes com banco V3 sintético contendo 22 tipos de inconsistência | ok |
| Ponta a ponta: banco gerado pelo **`server.py` da V3 via API**, incluindo o bug de sobrescrita de pasto, migrado a partir de uma cópia temporária | SUCESSO_COM_ALERTAS; 51 de 51 linhas preservadas; SHA-256 da origem inalterado |
| Operação sobre o banco migrado: pasto lotado bloqueado, primeira alocação registrada e `DELETE` bloqueado | ok |

Comando para rodar os testes: `python -m unittest discover -s backend/v4/testes`

O primeiro teste encontrou um defeito real na proposta: um `CHECK` com `length(trim(NULL))` resulta em NULL e por isso **aceitava** inativação sem motivo. Foi corrigido com `coalesce` em 10 restrições.

## 10. Próximas etapas (dependem de autorização)

1. Rodar a migração sobre uma **cópia do banco real** e revisar o relatório.
2. **Etapa 2: backend V4.** Camada de repositório e serviços sobre o novo schema; validação de entrada por lista de campos permitidos; endpoints de inativar, reativar, cancelar, anular, estornar e retificar; tirar o PBKDF2 e o SMTP de dentro da transação; limitar tentativas de login.
3. **Etapa 3: frontend.** Separar o `Sistema.tsx` em módulos sem mudar o layout; criar o módulo de Movimentação de Pastos; inativação nas telas; aceitar peso com casas decimais.
4. **Etapa 4:** painel de controle conforme o modelo visual.
5. Virada para a V4 com o rollback documentado acima.
