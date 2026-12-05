# 05 — Casos de uso

Atores, permissões e regras foram extraídos de `backend/v4/gestao/servicos/*`, `controladores.py` e `schema_tabelas.sql` (catálogo de permissões).

- **Permissão:** é verificada no backend em toda chamada. O frontend apenas esconde o que o usuário não pode usar.
- **Mensagens:** as mensagens entre aspas são as reais do sistema (lista completa em `09_MENSAGENS_SISTEMA.md`).

> No documento acadêmico 007 estes 32 casos de uso aparecem agrupados em 14 ("Gerenciar ..."). A correspondência está em [../../007/README.md](../../007/README.md#correspondência-dos-casos-de-uso).

## 1. Atores

| Ator | Descrição real | Como obtém acesso |
|---|---|---|
| **Visitante** | Pessoa não autenticada | — |
| **Gerente (proprietário)** | Perfil `gerente`: tem **todas as 44 permissões**, inclusive as exclusivas (`equipe.gerenciar`, `fazenda.gerenciar`, `auditoria.consultar`, `bovinos.retificar`) | Cadastra a propriedade na tela de acesso ("Sou gerente e quero cadastrar minha propriedade") |
| **Funcionário com acesso** | Perfil `funcionario`. Por padrão só tem `atividades.concluir` e `notificacoes.consultar`; o resto depende de concessão individual do gerente | Aceita o convite (código ou link `/?convite=CÓDIGO`) e cria a senha |
| **Funcionário sem acesso** | Cadastro de pessoa (`funcionarios`) **sem conta**: não entra no sistema, mas pode ser responsável e executor de atividades | Não acessa; é representado pelo gerente |
| **Sistema (agendado)** | Recalcula a cada 15 s (`GB_NOTIFICACOES_INTERVALO`), ao consultar notificações, as pendências da fazenda: vacinação atrasada ou próxima, reforços, alocação pendente, pasto lotado, atividades atrasadas, convites | Interno |

**Herança entre atores (diagrama de casos de uso):** o Gerente especializa o Funcionário com acesso, pois pode tudo o que ele pode. O Funcionário sem acesso só participa de casos de uso como responsável ou executor de atividade, registrado por outro ator.

## 2. Catálogo de casos de uso e permissões

| Nº | Caso de uso | Ator(es) | Permissão exigida (backend) |
|---|---|---|---|
| UC01 | Cadastrar propriedade e gerente | Visitante | pública |
| UC02 | Entrar / sair do sistema | Gerente, Funcionário | pública / sessão |
| UC03 | Aceitar convite | Visitante convidado | pública (código válido) |
| UC04 | Alterar a própria senha | Gerente, Funcionário | sessão |
| UC05 | Consultar painel de controle | Gerente, Funcionário | `painel.consultar` |
| UC06 | Pesquisar bovinos / abrir ficha | Gerente, Funcionário | `bovinos.consultar` |
| UC07 | Cadastrar bovino (sem pasto) | Gerente, Funcionário | `bovinos.cadastrar` |
| UC08 | Editar dados cadastrais do bovino | Gerente, Funcionário | `bovinos.editar` |
| UC09 | Registrar venda | Gerente, Funcionário | `bovinos.venda` |
| UC10 | Registrar morte | Gerente, Funcionário | `bovinos.morte` |
| UC11 | Inativar / reativar bovino | Gerente, Funcionário | `bovinos.inativar` / `bovinos.reativar` |
| UC12 | Retificar (desfazer venda/morte, corrigir identificação) | Gerente | `bovinos.retificar` (exclusiva) |
| UC13 | Cadastrar / editar / inativar / reativar pasto | Gerente, Funcionário | `pastos.cadastrar` / `.editar` / `.inativar` / `.reativar` |
| UC14 | Alocar ou transferir bovinos (individual ou coletivo) | Gerente, Funcionário | `movimentacoes.registrar` |
| UC15 | Estornar movimentação | Gerente, Funcionário | `movimentacoes.estornar` |
| UC16 | Manter tipos de vacina | Gerente, Funcionário | `vacinas.cadastrar` / `.editar` / `.inativar` / `.reativar` (consulta: `vacinas.consultar`) |
| UC17 | Aplicar vacina (individual ou coletiva) | Gerente, Funcionário | `vacinacoes.aplicar` |
| UC18 | Agendar vacinação (individual ou coletiva) | Gerente, Funcionário | `vacinacoes.agendar` |
| UC19 | Cancelar agendamento / anular ou retificar aplicação | Gerente, Funcionário | `vacinacoes.cancelar` / `vacinacoes.anular` (retificar: `.anular` + `.aplicar`) |
| UC20 | Manter medicamentos | Gerente, Funcionário | `medicamentos.*` |
| UC21 | Registrar / anular manejo | Gerente, Funcionário | `manejos.registrar` / `manejos.anular` |
| UC22 | Consultar histórico | Gerente, Funcionário | `historico.consultar` (ficha do bovino: `historico.consultar` ou `bovinos.consultar`) |
| UC23 | Cadastrar funcionário (com ou sem acesso) | Gerente | `equipe.gerenciar` |
| UC24 | Conceder / revogar acesso, reenviar convite | Gerente | `equipe.gerenciar` |
| UC25 | Definir permissões individuais | Gerente | `equipe.gerenciar` |
| UC26 | Inativar / reativar funcionário | Gerente | `equipe.gerenciar` |
| UC27 | Distribuir atividade / lançar atividade realizada | Gerente, Funcionário | `atividades.cadastrar` |
| UC28 | Concluir atividade | Responsável (com `atividades.concluir`) ou quem tem `atividades.cadastrar` | ver regra no UC28 |
| UC29 | Cancelar atividade | Gerente, Funcionário | `atividades.cancelar` |
| UC30 | Consultar e marcar notificações | Gerente, Funcionário | `notificacoes.consultar` |
| UC31 | Alterar / inativar / reativar a propriedade | Gerente | `fazenda.gerenciar` |
| UC32 | Consultar auditoria | Gerente | `auditoria.consultar` |

**Pré-condição comum a toda escrita:**

- sessão válida (caso contrário, 401 "Sessão inválida ou expirada. Entre novamente.");
- permissão (caso contrário, 403 "Você não tem permissão para realizar esta operação");
- fazenda ativa (caso contrário, 409 "Fazenda inativa: reative a fazenda para registrar novas operações").

**Pós-condição comum:**

- histórico e auditoria gravados pelos triggers;
- nenhuma exclusão física. `DELETE` → 405.

## 3. Especificação dos casos de uso principais

### UC01 — Cadastrar propriedade e gerente
- **Pré-condição:** e-mail ainda não cadastrado.
- **Fluxo principal:**
  1. O visitante informa nome, nome da fazenda, e-mail, senha e confirmação.
  2. O frontend confere a confirmação.
  3. O backend cria a fazenda e o usuário `gerente`, já autenticado (201).
- **Alternativos:** já tem conta → "Já tenho conta — entrar".
- **Exceção:**
  - confirmação diferente: "A confirmação da senha não confere.";
  - e-mail repetido: "E-mail já cadastrado" (409);
  - senha curta: "Senha: deve ter no mínimo 8 caracteres" (400).
- **Pós-condição:** fazenda ativa com um gerente; banco sem dados fictícios.

### UC02 — Entrar
- **Fluxo principal:** e-mail e senha → token de sessão (24 h) → painel, ou o primeiro módulo autorizado.
- **Exceção:**
  - credenciais erradas: "E-mail ou senha inválidos" (401);
  - 5 falhas por e-mail ou 30 por IP em 15 min: "Muitas tentativas de login sem sucesso. Aguarde 15 minutos e tente novamente." (429);
  - usuário inativo: "Usuário inativo. Procure o gerente da fazenda.";
  - fazenda inativa: "Fazenda inativa. Procure o gerente da fazenda.".
- **Sair:** revoga o token no servidor e volta à tela inicial, sem reaproveitar a rota da conta anterior.

### UC07 — Cadastrar bovino
- **Pré-condição:** `bovinos.cadastrar`.
- **Fluxo principal:**
  1. Informa identificação, marca, sexo, raça, nascimento e peso.
  2. O bovino é criado **ativo, vivo e pendente de alocação**, sem pasto.
  3. A ficha abre com "Bovino cadastrado com sucesso. Ele está pendente de alocação."
- **Exceção:**
  - identificação repetida: "Identificação já cadastrada nesta propriedade" (409);
  - nascimento futuro: "A data de nascimento não pode ser futura." (formulário) ou "Data de nascimento: …" (API);
  - envio de `pasto_id` pela API: o campo é rejeitado por "Campo não permitido" (V4) ou pela "Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial…" (compatibilidade V3 e trigger).
- **Pós-condição:**
  - histórico "cadastro";
  - notificação de alocação pendente para quem tem `bovinos.consultar`.

### UC09/UC10 — Registrar venda / morte
- **Pré-condição:**
  - `bovinos.venda` para venda e `bovinos.morte` para morte (permissões **separadas**);
  - bovino ativo e vivo.
- **Fluxo principal:**
  1. Na ficha, "Registrar venda" ou "Registrar morte".
  2. Informa a data e o motivo.
  3. Confirma em "Confirmar venda" ou "Confirmar morte".
- **Efeitos na mesma transação:**
  - o animal sai do pasto, com uma movimentação de saída;
  - os agendamentos de vacina pendentes são cancelados automaticamente;
  - a condição passa a VENDIDO ou MORTO;
  - é gerada uma notificação (morte com prioridade ALTA, venda INFORMATIVA).
- **Exceção:**
  - "Cadastro inativo: reative o bovino antes de registrar a baixa";
  - "O bovino já possui baixa registrada; para corrigi-la use a retificação autorizada";
  - "A data da baixa não pode ser anterior ao nascimento".
- **Pós-condição:** só o gerente pode desfazer, pelo UC12 (retificação com motivo de no mínimo 10 caracteres, auditada).

### UC14 — Alocar / transferir bovinos
- **Pré-condição:**
  - `movimentacoes.registrar`;
  - pasto de destino ativo;
  - bovinos ativos e vivos.
- **Fluxo principal:**
  1. Pesquisa e seleciona um ou mais bovinos (`SeletorBovinos`).
  2. Escolhe o pasto de destino (o seletor mostra as vagas), a data e o motivo.
  3. "Movimentar N bovino(s)".
- **Regras:**
  - a operação é **atômica**: ou todos são movimentados, ou nenhum;
  - animal sem pasto gera movimentação do tipo `ALOCACAO`; com pasto, `TRANSFERENCIA`;
  - na operação coletiva, as movimentações recebem o mesmo `lote_id`.
- **Exceção:**
  - "Capacidade insuficiente no pasto X: N vaga(s) para M animal(is). Nenhum animal foi movimentado.";
  - "Bovino X já está no pasto Y";
  - "O pasto X está inativo e não pode receber animais";
  - "Bovino X: somente animais ativos e vivos podem ser movimentados".
- **Pós-condição:** notificação "Movimentação concluída" para quem tem `movimentacoes.consultar`.

### UC15 — Estornar movimentação
- **Regra:** só a **última** movimentação do animal pode ser estornada, e o estorno devolve o animal à posição anterior com uma nova movimentação do tipo `ESTORNO`.
- **Exceção:**
  - "Somente a última movimentação do animal pode ser estornada";
  - "Esta movimentação já foi estornada";
  - "Estornos e posições migradas da V3 não podem ser estornados".

### UC17/UC18 — Vacinar / agendar
- **Pré-condição:**
  - tipo de vacina ativo;
  - bovinos ativos e vivos.
- **Aplicação:**
  - data de aplicação (não pode ser futura), dose, lote do produto e observações;
  - se o bovino tem agendamento pendente da mesma vacina, ele é **baixado automaticamente**;
  - o reforço é calculado pela periodicidade da vacina.
- **Agendamento:** data prevista, que não pode estar no passado. Cada bovino só pode ter **um** agendamento pendente por vacina.
- **Exceção (regras do tipo de vacina):**
  - sexo indicado;
  - idade mínima e máxima em meses na data;
  - dose única já aplicada;
  - intervalo mínimo entre doses;
  - aplicação duplicada na mesma data.

  Cada uma tem mensagem própria; ver o documento 09.

### UC23 — Cadastrar funcionário
- **Fluxo A (sem acesso):** nome, função, tipo de vínculo, telefone, CPF, data de início, observações → "Cadastrar funcionário". Não há e-mail, senha nem convite.
- **Fluxo B (com acesso):**
  1. Além dos dados de A, informa o e-mail e marca as permissões desejadas.
  2. "Cadastrar e enviar convite".
  3. Com SMTP configurado, o convite é enviado por e-mail. Sem SMTP, o código e o link aparecem para o gerente copiar.
- **Exceção:**
  - "CPF: inválido" (dígitos verificadores);
  - "CPF já cadastrado nesta propriedade";
  - "E-mail já cadastrado";
  - "Funcionário com acesso ao sistema precisa de e-mail".

### UC25 — Definir permissões individuais
- **Fluxo:**
  1. Na ficha do funcionário com acesso, o gerente marca ou desmarca as permissões, agrupadas por módulo e com a descrição de cada uma.
  2. "Salvar permissões". Só as diferenças são enviadas.
  3. "Permissões salvas. O efeito é imediato."
- **Alternativo:** "Restaurar padrão (só as próprias atividades)".
- **Exceção:**
  - "A permissão X é exclusiva do gerente";
  - "Permissões só se aplicam a funcionários com acesso ao sistema".
- **Pós-condição:**
  - a nova permissão vale na próxima requisição do funcionário;
  - o funcionário recebe a notificação "Suas permissões foram alteradas".

### UC24 — Revogar acesso
- **Efeito:**
  - a conta é inativada e **todas as sessões abertas são encerradas na hora**: a próxima chamada do funcionário recebe 401 e a tela volta ao login;
  - o cadastro de funcionário continua ativo e o histórico é preservado.
- **Exceção:** "Não é possível revogar o próprio acesso".

### UC28 — Concluir atividade
- **Regra:**
  - o próprio responsável conclui, com `atividades.concluir`;
  - quem tem `atividades.cadastrar` conclui em nome de qualquer funcionário, inclusive dos sem acesso, e pode indicar outro executor;
  - ficam gravados separadamente **quem executou** (`executado_por`) e **quem registrou** (`concluida_por`).
- **Exceção:**
  - "Somente o responsável ou quem distribui atividades pode concluí-la";
  - "Somente quem distribui atividades pode indicar outro executor";
  - "A atividade já foi concluída ou cancelada".

### UC30 — Notificações
- **Fluxo:**
  1. O sino mostra as não lidas e é atualizado a cada 60 s.
  2. A central lista as notificações com filtros de prioridade (ALTA, MÉDIA, INFORMATIVA), leitura e situação.
  3. "Marcar como lida" e "Marcar todas como lidas" estão disponíveis.
- **Regra:**
  - cada notificação exige uma permissão; o usuário só vê as dos módulos que pode consultar;
  - as notificações pessoais (atividade atribuída, permissões alteradas) vão só ao destinatário;
  - marcar como lida **não resolve** a pendência: ela some quando a situação real for corrigida.
