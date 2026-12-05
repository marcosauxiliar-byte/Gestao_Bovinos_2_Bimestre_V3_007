# Gestão de Bovinos V4 — Etapa 2: backend

Data: 02/12/2026 · Versão do backend: `4.0.0-etapa2`

Nesta etapa o backend V4 foi implementado sobre a modelagem relacional da Etapa 1.
O frontend, o `backend/server.py` da V3, a documentação acadêmica e o backup não
foram alterados. Nenhum commit, push ou migração definitiva foi realizado.

---

## 1. Revisão da modelagem (antes da implementação)

| # | Achado na modelagem da Etapa 1 | Tipo | Ajuste |
|---|---|---|---|
| 1 | Só o retorno de **MORTO** exigia retificação; a decisão de negócio exige o mesmo para **VENDIDO** | Conflito com regra | Trigger `tr_bovinos_morto_irreversivel` → `tr_bovinos_baixa_irreversivel` (qualquer baixa) |
| 2 | Funcionário tinha `bovinos.baixar` por padrão | Conflito com regra | Removido do padrão; agora só com permissão específica |
| 3 | Não havia permissões **por funcionário** | Lacuna | Tabela `usuario_permissoes` (concede/retira; nunca apagada; auditada) e coluna `permissoes.delegavel` |
| 4 | `tr_atividades_transicao` era coberto integralmente por `tr_atividades_final_imutavel` | Redundância | Removido |
| 5 | Movimentação só tinha o instante do registro, sem a data do manejo no campo | Lacuna | Coluna `movimentacoes.data_movimentacao` (não futura) |
| 6 | Tipos de vacina sem dose única nem intervalo entre doses | Lacuna | Colunas `dose_unica` e `intervalo_minimo_dias`; `vacinacoes.numero_dose` |
| 7 | Criação de fazenda não era auditada; inativação da fazenda não encerrava sessões | Lacuna | `tr_aud_fazendas_ins` e `tr_fazendas_inativar_revoga_sessoes` |
| 8 | Limitação de login precisaria de consulta sem índice | Desempenho | Índices parciais `ix_auditoria_login_email` e `ix_auditoria_login_ip` |
| 9 | Script de migração deixava conexão em memória aberta ao recusar a origem | Defeito | Corrigido (`migrar_v3_para_v4.py`, versão 4.0.1) |

**Divisão de responsabilidades (evita regra duplicada e conflitante):**
- **Banco (triggers):** invariantes que nunca podem ser violadas, mesmo por acesso direto ao arquivo. São elas: exclusão proibida, Regra 1, pasto só por movimentação, capacidade, máquinas de estado, isolamento, histórico e auditoria.
- **Serviços Python:** validação de entrada, permissões e regras que precisam de mensagem detalhada (critérios de vacina, intervalos, duplicidades). Cada serviço valida antes de gravar, e o trigger é a última barreira.

Resultado: **23 tabelas, 109 triggers, 28 índices explícitos**. Os 39 testes da Etapa 1 continuam passando sem alteração.

---

## 2. Arquitetura

```
HTTP ─► servidor_http ─► aplicacao ─► controladores (API V4) ─┐
          limites,         rotas,       compat_v3 (API V3) ────┤─► servicos ─► repositorios ─► banco (SQLite)
          cabeçalhos       autenticação,                       │   regras,       SQL           conexão, schema,
                           erros                               │   permissões,                 transações
                                                               │   transações
```

- **Orientação a objetos:** um serviço por área (`ServicoBovinos`, `ServicoMovimentacoes`, `ServicoVacinacoes`...). Há também um repositório por tabela, um `Contexto` para o usuário autenticado e uma hierarquia de exceções (`ErroValidacao`, `ErroPermissao`, `ErroConflito`...).
- **Transações:** uma por operação, com `BEGIN IMMEDIATE`. São reentrantes na mesma thread, então operações compostas (ex.: saída do pasto + baixa + cancelamento de agendamentos) são atômicas. A conexão é sempre fechada.
- **Sem dependências externas:** só a biblioteca padrão do Python (como na V3). Python 3.10+ e SQLite 3.37+.

### Estrutura de diretórios

```
backend/
├── server.py                     V3 original (inalterado; caminho de rollback)
└── v4/
    ├── servidor.py               ponto de entrada do backend V4
    ├── schema_tabelas.sql        modelagem (revisada nesta etapa)
    ├── schema_regras.sql         triggers (revisados nesta etapa)
    ├── migrar_v3_para_v4.py      migração V3 → V4 (preservada; correção pontual)
    ├── gestao/
    │   ├── __init__.py           versão
    │   ├── config.py             configuração por variáveis de ambiente
    │   ├── banco.py              conexão, criação/validação do schema, transações
    │   ├── erros.py              exceções e tradução de erros do SQLite
    │   ├── seguranca.py          PBKDF2, tokens, códigos de convite
    │   ├── validacao.py          esquemas de entrada (campos permitidos por operação)
    │   ├── modelos.py            Contexto do usuário e vocabulários
    │   ├── tempo.py              datas no fuso de Brasília
    │   ├── email.py              envio SMTP (fora das transações)
    │   ├── repositorios.py       acesso a dados (SQL parametrizado)
    │   ├── rotas.py              roteador, requisição e resposta
    │   ├── controladores.py      API V4 (/api/v4/...)
    │   ├── compat_v3.py          adaptador da API V3 (/api/state, /api/save, /api/batch...)
    │   ├── aplicacao.py          composição, autenticação e tratamento de erros
    │   ├── servidor_http.py      servidor HTTP, limites e cabeçalhos de segurança
    │   └── servicos/
    │       ├── base.py           pré-condições comuns (permissão, fazenda ativa)
    │       ├── autenticacao.py   cadastro do fazendeiro, convite, login, sessão, senha
    │       ├── equipe.py         fazenda, funcionários, convites, permissões
    │       ├── rebanho.py        bovinos, baixa, inativação, retificação
    │       ├── pastos.py         pastos e movimentações (alocação/transferência/estorno)
    │       ├── sanidade.py       tipos de vacina, vacinações, medicamentos, manejo
    │       ├── atividades.py     atividades (tarefas)
    │       └── consultas.py      histórico, auditoria, indicadores do painel
    └── testes/
        ├── apoio.py              servidor real + banco temporário para os testes
        ├── test_regras_v4.py     28 testes do schema (Etapa 1)
        ├── test_migracao_v3_v4.py 11 testes da migração (Etapa 1)
        ├── test_api_v4.py        40 testes de integração da API V4
        └── test_compat_v3.py     7 testes de regressão da API V3
```

---

## 3. Regras de negócio implementadas

### Bovinos (regra obrigatória)
- O cadastro novo nasce com situação cadastral **Ativo**, condição **Vivo**, alocação **Pendente** e pasto `NULL`.
- **O pasto não é aceito no cadastro.** Se vier `pasto`, `pasto_id`, `pasto_nome` ou `situacao_alocacao`, a resposta é 400 com mensagem explicativa, e o trigger do banco também recusa.
- **A edição cadastral não altera pasto, identificação, condição nem situação.** Cada operação tem seu próprio endpoint: editar, baixa, inativar, reativar, retificar e movimentar.
- **Identificação única por propriedade**, sem distinção de maiúsculas. A mesma identificação pode existir em fazendas diferentes.
- **Validações de dados:** nascimento não futuro; peso positivo com até 2 casas, aceitando `320.5` e `"320,5"`; sexo Fêmea ou Macho; raça e marca obrigatórias.

### Movimentação de Pastos
- **Alocação inicial e transferências** são individuais ou coletivas (até 500 animais) e só acontecem por `POST /api/v4/movimentacoes`.
- **Dados registrados:** origem, destino, data da movimentação, motivo (obrigatório), responsável, instante do registro e lote (nas coletivas).
- **Validações:** destino ativo, capacidade, animal ativo e vivo, animal já no destino, data não futura e não anterior ao nascimento.
- **Lote atômico:** se um animal falhar, nenhum é movido. A capacidade é garantida também sob concorrência (testado com 8 requisições simultâneas).
- **Estorno:** apenas da última movimentação do animal, com motivo. A movimentação original continua registrada.
- **Histórico:** a primeira entrada em pasto é registrada como `PRIMEIRA_ALOCACAO`.

### Ativação e inativação (motivo obrigatório; nada é excluído)

| Cadastro | Regras |
|---|---|
| Bovino | Libera a vaga (movimentação de saída) e cancela os agendamentos pendentes. Reativar não altera a condição. |
| Pasto | Não inativa com animais. Inativo não recebe animais. Reativação verifica nome duplicado. |
| Tipo de vacina / Medicamento | Inativo não pode ser usado em vacinação ou manejo. Nome único só entre os ativos. |
| Funcionário | Sessões revogadas na hora (trigger). Login recusado. Não é possível inativar o próprio usuário nem o último gerente. |
| Fazenda | Sessões dos funcionários revogadas e login dos funcionários recusado. O gerente só consulta e pode reativar. Novas operações ficam bloqueadas. |

### Venda, morte e retificação
- **Venda ou morte:** operação `baixa` com data (não futura, não anterior ao nascimento) e motivo. Libera o pasto e cancela agendamentos.
- **Funcionário:** só registra venda ou morte com a permissão específica `bovinos.baixar`, concedida pelo gerente.
- **Desfazer venda ou morte e corrigir identificação:** só por **retificação autorizada pelo gerente**, com motivo de pelo menos 10 caracteres. Cada retificação é de uso único, auditada, e garantida também pelo banco. O animal que volta a Vivo fica pendente de alocação.

### Vacinação
- **Aplicação direta,** individual ou coletiva, sem agendamento obrigatório. Se existir agendamento pendente da mesma vacina, a aplicação o cumpre.
- **Agendamento:** data prevista não pode estar no passado; no máximo um pendente por animal e vacina.
- **Critérios de aplicação:** sexo indicado e idade mínima e máxima (em meses) na data da aplicação.
- **Dose única:** recusa uma segunda aplicação.
- **Intervalo mínimo entre doses:** a mensagem informa a data liberada.
- **Duplicidade:** mesma vacina, mesmo animal, mesma data é recusada.
- **Periodicidade:** `intervalo_reforco_dias` calcula a próxima dose (`proxima_dose_em`). O painel lista os reforços vencidos e os próximos 30 dias.
- **Número da dose:** fica gravado (1 = primeira, >1 = reforço).
- **Correções:** cancelar agendamento, anular aplicação, ou retificar (anula e lança a correta, ligada à anulada).
- **Lote atômico,** como nas movimentações.

### Manejo, medicamentos e atividades
- **Manejo:**
  - pode vincular um medicamento ativo, com dose e unidade;
  - a data não pode ser futura, anterior ao nascimento nem posterior à baixa;
  - só pode ser anulado, nunca editado.
- **Atividades:**
  - o gerente distribui e cancela (com motivo);
  - o responsável conclui;
  - o funcionário vê só as próprias.

### Permissões
- **Gerente:** tem todas as permissões.
- **Funcionário:** recebe o padrão do perfil (equivalente à V3, exceto venda e morte). O gerente pode conceder ou retirar permissões individualmente com `PUT /api/v4/usuarios/{id}/permissoes`.
- **Exclusivas do gerente (não delegáveis):** `bovinos.retificar`, `fazenda.gerenciar`, `equipe.gerenciar` e `auditoria.consultar`.

---

## 4. Segurança (achados da auditoria da V3)

| Achado da V3 | Correção na V4 |
|---|---|
| Sem limite de tentativas de login | 5 falhas por e-mail ou 30 por IP em 15 min resultam em HTTP 429 com `Retry-After`. Contagem persistente (auditoria) e configurável. |
| Senhas | PBKDF2-SHA256 com 600 mil iterações e sal aleatório. As senhas da V3 (formato `sal:hash`) continuam válidas. Para e-mail inexistente o tempo de resposta é o mesmo. |
| Sessões | O token é guardado só como SHA-256 e expira em 24 h. É revogado no logout, na inativação do usuário ou da fazenda e na troca de senha (as outras sessões). |
| Permissão só por perfil | Permissões por funcionário, verificadas em todo serviço. |
| Isolamento entre propriedades | Toda consulta filtra pela fazenda da sessão, e o banco usa chaves estrangeiras compostas. Testado: outra fazenda recebe 404. |
| Lock durante PBKDF2 e SMTP | O hash é calculado e o e-mail enviado **fora** da transação. Se o envio falhar, o convite é cancelado. |
| Conexões não fechadas | Uma conexão por operação, fechada em `finally`. O próprio teste de regressão comprovou o vazamento no `server.py` da V3. |
| Atribuição em massa de campos e sobrescrita integral | Cada operação tem esquema próprio. Campo não declarado gera erro 400, e as atualizações são parciais (só as colunas alteradas). |
| Tratamento de erros HTTP | Códigos 400, 401, 403, 404, 405, 409, 413, 415, 429, 502 e 503. Mensagens do SQLite (com nomes de tabela) nunca chegam ao cliente; erro inesperado gera 500 genérico, registrado só no log. |
| Tamanho e formato | Corpo limitado a 64 KB. Exige JSON com `Content-Type` correto, objeto na raiz e nenhum aninhamento excessivo. Envio fragmentado é recusado. Tempo limite de 30 s por conexão. Query string só com parâmetros declarados. |
| Mensagens em inglês | Todas as mensagens estão em português brasileiro. |
| Informações internas | O cabeçalho `Server` não expõe a versão do Python. Usam-se `nosniff`, `X-Frame-Options: DENY` e `Referrer-Policy`. Hash de senha nunca aparece em respostas nem na auditoria. |
| `DELETE` | Toda tentativa recebe 405 com orientação (inativar, cancelar, anular ou estornar), e o banco bloqueia `DELETE` por trigger. |

---

## 5. Endpoints

**Formato comum:**
- O token vai no cabeçalho `Authorization: Bearer <token>`.
- Listas retornam `{"itens": [...], "total": n}` e criações retornam 201.
- Erros retornam `{"error": "mensagem"}`.

| Método | Endereço | Permissão |
|---|---|---|
| GET | `/api/v4/saude` | pública |
| POST | `/api/v4/auth/cadastro` (fazendeiro + fazenda) | pública |
| POST | `/api/v4/auth/convites/aceitar` | pública (código do convite) |
| POST | `/api/v4/auth/login` | pública (limitada) |
| POST | `/api/v4/auth/logout` · GET `/api/v4/auth/sessao` · POST `/api/v4/auth/senha` | autenticado |
| GET / PATCH | `/api/v4/fazenda` | consultar / `fazenda.gerenciar` |
| POST | `/api/v4/fazenda/inativar` · `/reativar` | `fazenda.gerenciar` |
| GET | `/api/v4/usuarios` | `painel.consultar` |
| POST | `/api/v4/usuarios/{id}/inativar` · `/reativar` | `equipe.gerenciar` |
| GET / PUT | `/api/v4/usuarios/{id}/permissoes` | `equipe.gerenciar` (ou o próprio usuário, só leitura) |
| GET | `/api/v4/permissoes` (catálogo) | `painel.consultar` |
| GET / POST | `/api/v4/convites` · POST `/api/v4/convites/{id}/cancelar` | `equipe.gerenciar` |
| GET / POST | `/api/v4/bovinos` (`?q=&condicao=&situacao_alocacao=&ativo=&pasto_id=`) | consultar / `bovinos.cadastrar` |
| GET / PATCH | `/api/v4/bovinos/{id}` | consultar / `bovinos.editar` |
| POST | `/api/v4/bovinos/{id}/inativar` · `/reativar` | `bovinos.inativar` |
| POST | `/api/v4/bovinos/{id}/baixa` | `bovinos.baixar` |
| POST | `/api/v4/bovinos/{id}/retificacoes` | `bovinos.retificar` (gerente) |
| GET | `/api/v4/bovinos/{id}/historico` | `painel.consultar` |
| GET / POST | `/api/v4/pastos` · GET / PATCH `/api/v4/pastos/{id}` | consultar / `pastos.gerenciar` |
| POST | `/api/v4/pastos/{id}/inativar` · `/reativar` | `pastos.gerenciar` |
| GET / POST | `/api/v4/movimentacoes` (`?bovino_id=&pasto_id=&lote_id=`) | consultar / `movimentacoes.registrar` |
| POST | `/api/v4/movimentacoes/{id}/estornar` | `movimentacoes.estornar` |
| GET / POST / PATCH | `/api/v4/tipos-vacina[/{id}]` · `/inativar` · `/reativar` | consultar / `vacinas.gerenciar` |
| GET | `/api/v4/vacinacoes` (`?status=&bovino_id=&tipo_vacina_id=`) | `painel.consultar` |
| POST | `/api/v4/vacinacoes/agendamentos` | `vacinacoes.agendar` |
| POST | `/api/v4/vacinacoes/aplicacoes` (direta) · `/api/v4/vacinacoes/{id}/aplicar` | `vacinacoes.aplicar` |
| POST | `/api/v4/vacinacoes/{id}/cancelar` · `/anular` | `vacinacoes.cancelar` |
| POST | `/api/v4/vacinacoes/{id}/retificar` | `vacinacoes.cancelar` + `vacinacoes.aplicar` |
| GET / POST / PATCH | `/api/v4/medicamentos[/{id}]` · `/inativar` · `/reativar` | consultar / `medicamentos.gerenciar` |
| GET / POST | `/api/v4/manejos` · POST `/api/v4/manejos/{id}/anular` | consultar / `manejos.registrar` / `manejos.anular` |
| GET / POST | `/api/v4/atividades` · POST `/{id}/concluir` · `/{id}/cancelar` | consultar / `atividades.gerenciar` (concluir: responsável) |
| GET | `/api/v4/historico` (`?bovino_id=&limite=`) | `painel.consultar` |
| GET | `/api/v4/auditoria` (`?entidade=&registro_id=&acao=&usuario_id=&limite=`) | `auditoria.consultar` (gerente) |
| GET | `/api/v4/painel/indicadores` | `painel.consultar` |

**O que o painel (`/api/v4/painel/indicadores`) calcula, sempre a partir do banco:**
- **rebanho:** cadastros, ativos e vivos, pendentes de alocação, alocados, vendidos, mortos, inativos, por sexo e peso médio;
- **pastos:** ocupação por pasto, taxa de ocupação e pastos lotados;
- **vacinação:** agendamentos pendentes, atrasados e próximos 7 dias; aplicações em 30 dias; reforços vencidos e a vencer, com a lista;
- **manejos:** quantidade e distribuição por categoria;
- **movimentações**, **atividades** (pendentes, atrasadas e concluídas), **equipe** e **cadastros ativos**.

---

## 6. Compatibilidade com o frontend atual (API V3)

O adaptador `compat_v3.py` mantém `/api/register`, `/api/join`, `/api/login`, `/api/logout`, `/api/state`, `/api/invite`, `/api/save` e `/api/batch` **com o mesmo formato**. Ele só traduz os dados (identificação no campo `id`, vínculos por nome) e chama os mesmos serviços, com as mesmas validações e permissões.

O teste `TestContratoV3xV4` executa o mesmo roteiro do frontend no `server.py` original e na V4 e compara `/api/state`: mesmas coleções, mesmos campos e mesmos dados de bovinos, vacinações e tarefas.

**Diferenças intencionais (regras novas):**
1. Campos não previstos (ex.: `admin`) são recusados. A V3 os gravava.
2. Pasto informado no cadastro é recusado. Pasto diferente do atual na edição da ficha é recusado.
3. Editar um pasto via `/api/save` com `id` é recusado; a V3 sobrescrevia e renomeava, deixando animais órfãos.
4. Nome de vacina duplicado entre os ativos é recusado.
5. Na ficha, **Vendido ou Morto → Ativo** é recusado com orientação para a retificação. Ativo → Vendido ou Morto vira uma baixa com a data de hoje.
6. Funcionário sem `bovinos.baixar` não consegue marcar venda ou morte.
7. Movimentar um animal para o pasto onde ele já está é recusado; a V3 gravava uma movimentação "X → X".
8. `/api/state`:
   - lista só pastos e vacinas **ativos**;
   - mostra `situacao: "Inativo"` para cadastro inativado;
   - o histórico tem rótulos legíveis ("Primeira alocação", "Venda"...);
   - o peso é numérico;
   - manejos anulados não aparecem.

**Mudanças de contrato necessárias na Etapa 3 (frontend):**
- Migrar para `/api/v4`, usando o `id` técnico (UUID) do bovino e exibindo `identificacao`.
- Exibir botões e telas conforme `permissoes` de `/api/v4/auth/sessao`, e não mais por `role`.
- **Bovinos:**
  - a ficha deixa de enviar `pasto` e `situacao`;
  - criar telas próprias para baixa (data e motivo), inativar e reativar, e retificação (gerente);
  - campo de peso com `step="0.01"`, porque hoje o navegador bloqueia decimais.
- **Movimentação:** pedir motivo e data, e permitir estorno.
- **Vacinação:**
  - aplicação direta para qualquer animal apto (a tela atual esconde os já vacinados, o que impede reforço sem agendamento);
  - exibir número da dose e próxima dose;
  - permitir cancelar, anular e retificar;
  - "Sexo indicado" como seleção (Fêmea, Macho, Ambos) e campos de idade, intervalo, periodicidade e dose única.
- **Novas telas:** medicamentos, edição e inativação de pastos, gestão de permissões e inativação de funcionários.
- Usar `GET /api/v4/painel/indicadores` como fonte do painel.

---

## 7. Testes

| Arquivo | Testes | Resultado |
|---|---|---|
| `test_regras_v4.py` (Etapa 1, sem alteração) | 28 | 28 aprovados |
| `test_migracao_v3_v4.py` (Etapa 1, sem alteração) | 11 | 11 aprovados |
| `test_api_v4.py` (novo) | 40 | 40 aprovados |
| `test_compat_v3.py` (novo) | 7 | 7 aprovados |
| **Total** | **86** | **86 aprovados, 0 reprovados** |

**Cobertura exigida (seção 10 da autorização):**
- **Regras do bovino:** cadastro sem pasto, tentativa com pasto, primeira alocação, transferência individual e coletiva, capacidade máxima e rollback do lote.
- **Ciclo de vida:** ativação e inativação (bovino, pasto, vacina, medicamento, funcionário e fazenda) e proibição de exclusão (API e banco).
- **Permissões e acesso:** funcionário sem permissão, funcionário inativo e isolamento entre fazendas.
- **Vacinação:** direta, agendada e reforço (intervalo mínimo, dose única, duplicidade, periodicidade).
- **Baixa e correções:** venda e morte, retificação autorizada e preservação do histórico.
- **Entrada:** campos não permitidos.

**Testes adicionais:**
- limite de login, logout e troca de senha;
- limites e formato HTTP (413, 415, JSON inválido e muito aninhado);
- senhas e tokens não gravados em claro;
- concorrência na capacidade dos pastos;
- convites (uso único e falha de envio) e indicadores do painel;
- regressão V3 × V4;
- banco gerado pelo `server.py` da V3, migrado e aberto pelo backend V4, com login usando a senha da V3.

```
python -m unittest discover -s backend/v4/testes        (na raiz do projeto)
```

---

## 8. Como executar

**Backend V4.** Na raiz do projeto, com Python 3.10 ou superior:
```
python backend/v4/servidor.py
```
- Na primeira execução, cria `dados_v4.sqlite3` **vazio**: apenas perfis e permissões, sem dados fictícios. O primeiro fazendeiro se cadastra na tela inicial ("Gerente").
- Variáveis opcionais: `GB_DB_PATH`, `HOST` (padrão `127.0.0.1`), `PORT` (padrão `8000`), `GB_SESSAO_HORAS`, `GB_LOGIN_MAX_FALHAS_EMAIL`, `GB_LOGIN_JANELA_MINUTOS` e `GB_TAMANHO_MAXIMO_CORPO`.
- Convites: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` e `PUBLIC_URL`.
- Um banco da V3 é **recusado sem alteração**; é preciso migrá-lo antes (somente com autorização).

**Frontend (inalterado).** Em outro terminal:
```
cd frontend
npm ci          (somente na primeira vez; baixa as dependências do npm)
npm run dev     (http://localhost:5173 — o Vite encaminha /api para a porta 8000)
```
Ou gere o build com `npm run build` e acesse `http://127.0.0.1:8000`: o backend V4 serve `frontend/dist`.

**Rollback:** basta voltar a executar `python backend/server.py` (V3). O banco da V3 nunca é tocado pela V4.

---

## 9. Pendências e riscos

- **Teste no navegador:** não foi executado. `frontend/node_modules` não existe, e instalar as dependências exige baixar pacotes do npm, o que depende de autorização. A compatibilidade foi validada por contrato de API contra o `server.py` real.
- **Docker:** o `Dockerfile` continua iniciando a V3, porque a virada para a V4 ainda não foi autorizada. Para a V4 será preciso `HOST=0.0.0.0` e `GB_DB_PATH`.
- **SMTP real:** não testado. Os testes usam um enviador em memória.
- **Sem recuperação de senha** ("esqueci a senha"). Sem paginação: as listas têm limite de segurança.
- **Atrás de proxy reverso**, o limite por IP vê o IP do proxy. O HTTPS deve ser feito pelo proxy.
- **Sessões expiradas** permanecem na tabela (não há exclusão); arquivamento pode ser planejado depois.
- **Migração definitiva:** não executada; nenhum banco real foi encontrado.
