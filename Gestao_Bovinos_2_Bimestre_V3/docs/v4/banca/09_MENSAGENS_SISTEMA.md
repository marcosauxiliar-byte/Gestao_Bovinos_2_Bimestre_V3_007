# 09 — Mensagens do sistema

**Origem dos textos:** são os textos exatos do código.

- **Frontend:** `frontend/src/paginas/*.tsx` e `componentes/*.tsx`.
- **Backend:** argumentos das exceções em `backend/v4/gestao/**/*.py`.
- **Banco:** `RAISE(ABORT, '...')` em `backend/v4/schema_*.sql`.

**Como aparecem na tela:**

- as mensagens de sucesso, em verde, logo abaixo do formulário;
- as de erro, em vermelho, com o texto devolvido pelo servidor no campo `error`.

**Códigos:** a numeração usada no documento acadêmico (MSGS, MSGC, MSGE e MSGI, inclusive as notificações) está em [../../007/MENSAGENS_007.md](../../007/MENSAGENS_007.md).

**Partes variáveis:** o texto entre `<...>` é preenchido com o dado real (identificação do bovino, nome do pasto, datas em dd/mm/aaaa...).

## 1. Mensagens de sucesso

| Mensagem | Tela / comando | Condição |
|---|---|---|
| Bovino cadastrado com sucesso. Ele está pendente de alocação. | Novo bovino → Salvar | Bovino criado (abre a ficha) |
| Dados atualizados. | Ficha → Salvar alterações | Edição do bovino aceita |
| Venda registrada. / Morte registrada. | Ficha → Confirmar venda / morte | Baixa registrada |
| Cadastro inativado. / Cadastro reativado. | Ficha do bovino; Tipos de vacina; Medicamentos | Inativação / reativação aceita |
| Retificação registrada. | Ficha → Retificar | Retificação do gerente gravada |
| Pasto cadastrado. / Pasto atualizado. / Pasto inativado. | Pastos | Operação aceita |
| Pasto `<nome>` reativado. | Pastos → Reativar | Reativação aceita |
| `<nome>` reativado. | Tipos de vacina / Medicamentos → Reativar | Reativação aceita |
| Cadastro realizado. / Cadastro atualizado. | Tipos de vacina, Medicamentos, Funcionário (editar) | Operação aceita |
| `<N>` bovino(s) movimentado(s) para `<pasto>`. | Movimentação de pastos | Movimentação atômica concluída |
| `<N>` aplicação(ões) registrada(s). / `<N>` agendamento(s) criado(s). | Vacinações → Vacinar / agendar | Lançamento coletivo aceito |
| Aplicação registrada. / Agendamento cancelado. / Aplicação anulada. | Vacinações (diálogos) | Operação aceita |
| Manejo registrado. / Manejo anulado. | Manejo; ficha | Operação aceita |
| Atividade distribuída. / Atividade registrada como realizada. | Atividades | Criação aceita |
| Atividade concluída. / Atividade cancelada. | Atividades (diálogos) | Operação aceita |
| Funcionário inativado. / Funcionário reativado. | Funcionário | Operação aceita |
| Acesso concedido. / Acesso revogado. | Funcionário | Operação aceita |
| Novo convite gerado. | Funcionário → Reenviar convite | Novo código gerado (o anterior é cancelado) |
| Permissões salvas. O efeito é imediato. | Funcionário → Salvar permissões | Alterações gravadas |
| Senha alterada. As outras sessões abertas foram encerradas. | Configurações → Alterar senha | Senha trocada |
| Dados da propriedade atualizados. | Configurações → Salvar nome | Nome da fazenda alterado |

## 2. Mensagens de confirmação (diálogos)

Todas as confirmações usam um diálogo próprio (`<dialog>`), nunca o `confirm()` do navegador. Sem o diálogo confirmado, nada é enviado ao servidor.

| Título do diálogo | Texto / campos | Botão de confirmação |
|---|---|---|
| Registrar venda / Registrar morte | "O bovino `<id>` sairá do pasto e do rebanho ativo. A operação fica registrada no histórico e só pode ser desfeita por retificação autorizada pelo gerente." + Data + Motivo | Confirmar venda / Confirmar morte |
| Inativar cadastro | Motivo | Inativar |
| Retificação autorizada | "Correção excepcional, registrada em auditoria com valor anterior, valor novo e motivo." + Campo, Valor novo, Motivo (≥ 10) | Retificar |
| Inativar pasto `<nome>` | Motivo | Inativar |
| Inativar `<nome>` (vacina/medicamento) | Motivo | Inativar |
| Estornar movimentação | Motivo | Estornar |
| Aplicar `<vacina>` em `<bovino>` | Data de aplicação, dose, lote | Registrar aplicação |
| Cancelar agendamento | Motivo | Cancelar agendamento |
| Anular aplicação | Motivo | Anular |
| Anular manejo | Motivo | Anular |
| Concluir atividade | descrição da atividade + Executada por, Data, Observação | Concluir |
| Cancelar atividade | Motivo | Cancelar atividade |
| Inativar `<funcionário>` | "O acesso ao sistema também é encerrado. O histórico de atividades é preservado." + Motivo, Data de encerramento | Inativar |
| Revogar acesso ao sistema | Motivo | Revogar acesso |
| Conceder acesso ao sistema | "Será enviado um convite para o funcionário criar a senha. Ajuste as permissões depois de conceder." (ou "A conta anterior será reativada com a mesma senha.") + E-mail | Conceder acesso |

## 3. Mensagens de erro e aviso do frontend (antes de enviar)

| Mensagem | Condição |
|---|---|
| A confirmação da senha não confere. | Cadastro/convite: senha ≠ confirmação |
| A confirmação da nova senha não confere. | Configurações: nova senha ≠ confirmação |
| A data de nascimento não pode ser futura. | Bovino: nascimento depois de hoje |
| Selecione ao menos um bovino. | Movimentação ou vacinação coletiva sem seleção |
| Nenhuma alteração para salvar. | Salvar permissões sem mudança |
| Nenhum tipo de vacina ativo. Cadastre em Tipos de vacina antes de registrar vacinações. | Vacinações sem vacina ativa |
| Nenhum medicamento ativo cadastrado | Manejo de medicamento/vermífugo sem medicamentos |
| Sua sessão foi encerrada. Entre novamente. | O servidor respondeu 401 (sessão revogada ou expirada) |
| Acesso não autorizado | Rota aberta sem a permissão exigida |
| Página não encontrada / Bovino não encontrado. / Funcionário não encontrado. | Endereço ou registro inexistente (ou de outra fazenda) |
| `<n>` já está(ão) neste pasto (serão recusados) | Aviso antes de movimentar animais que já estão no destino |
| Pesquise ou aplique um filtro para listar os bovinos. / Nenhum registro encontrado. | Estados vazios |
| Nenhum bovino encontrado com esses critérios. | Pesquisa de bovinos sem resultado |
| `<N>` bovino(s) entrando · `<V>` vaga(s) disponível(is) — capacidade insuficiente. | Movimentação: seleção maior que as vagas do destino; o botão Movimentar fica desabilitado |

Os campos obrigatórios e os limites (`required`, `maxLength`, `min`, `max`) também são bloqueados pelo navegador, que mostra a mensagem nativa em português.

Mensagens nativas do navegador conferidas no Google Chrome em português (04/12/2026):

| Mensagem | Condição |
|---|---|
| Preencha este campo. | Campo obrigatório vazio ao clicar em Salvar ou confirmar |
| Selecione um item da lista. | Lista obrigatória sem opção escolhida |
| O valor deve ser `<data de hoje>` ou anterior. | Data futura em campo que não a aceita (por exemplo, nascimento) |

## 4. Mensagens de erro do servidor, por condição

### Autenticação e sessão

| HTTP | Mensagem | Condição |
|---|---|---|
| 401 | E-mail ou senha inválidos | Login com e-mail inexistente ou senha errada (mesma mensagem nos dois casos) |
| 401 | Sessão inválida ou expirada. Entre novamente. | Token ausente, expirado ou revogado |
| 401 | Usuário inativo. Procure o gerente da fazenda. | Login de conta inativada |
| 401 | Fazenda inativa. Procure o gerente da fazenda. | Login de funcionário com a fazenda inativa |
| 429 | Muitas tentativas de login sem sucesso. Aguarde 15 minutos e tente novamente. | 5 falhas por e-mail ou 30 por IP em 15 min (com o cabeçalho `Retry-After`) |
| 400 | Convite inválido ou expirado | Código errado, usado, cancelado ou com mais de 48 h |
| 409 | E-mail já cadastrado | Cadastro ou convite com e-mail existente |
| 400 | Senha atual incorreta | Alterar senha |
| 400 | Senha: deve ter no mínimo 8 caracteres | Senha curta |

### Permissão e regras gerais

| HTTP | Mensagem | Condição |
|---|---|---|
| 403 | Você não tem permissão para realizar esta operação | Falta a permissão exigida pelo endpoint |
| 409 | Fazenda inativa: reative a fazenda para registrar novas operações | Qualquer escrita com a fazenda inativa |
| 405 | Exclusão definitiva não é permitida. Utilize a inativação, o cancelamento ou a anulação. | Qualquer `DELETE` |
| 400 | Informe o campo "`<rótulo>`" | Campo obrigatório ausente |
| 400 | Campo não permitido nesta operação: `<campo>` | Campo não declarado no corpo (ex.: `pasto_id` no cadastro) |
| 400 | `<rótulo>`: `<problema>` | Validação de formato (ex.: "Data de nascimento: não pode ser futura", "CPF: inválido", "E-mail: formato inválido") |
| 400 | Nenhum campo informado para alteração | PATCH vazio |
| 404 | `<Registro>` não encontrado | Id inexistente **ou de outra fazenda** (o isolamento não revela a existência) |
| 409 | Registro duplicado: já existe um cadastro com estes dados | Unicidade violada no banco |
| 413 | Requisição muito grande (máximo de 64 KB) | Corpo acima do limite |
| 415 | Envie os dados em JSON (Content-Type: application/json) | Corpo em outro formato |
| 503 | Banco de dados ocupado; tente novamente em instantes | Bloqueio do SQLite por mais de 10 s |
| 500 | Erro interno do servidor | Falha inesperada (o detalhe vai só para o log) |

### Bovinos

| Mensagem | Condição |
|---|---|
| Identificação já cadastrada nesta propriedade | Identificação repetida |
| Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial. Ele fica pendente de alocação; use o módulo Movimentação de Pastos. | Tentativa de cadastrar com pasto (API V3 / trigger) |
| O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos | Tentativa de mudar o pasto por edição |
| Cadastro inativo: reative o bovino antes de editar | Edição de bovino inativo |
| Cadastro inativo: reative o bovino antes de registrar a baixa | Venda/morte de bovino inativo |
| O bovino já possui baixa registrada; para corrigi-la use a retificação autorizada | Segunda baixa |
| A data da baixa não pode ser anterior ao nascimento | Data inválida |
| O bovino já está inativo / O bovino já está ativo | Inativar/reativar repetido |
| O valor novo é igual ao atual | Retificação sem mudança |
| Venda ou morte só pode ser desfeita por retificação autorizada pelo gerente | (trigger) mudança direta da condição |

### Pastos e movimentações

| Mensagem | Condição |
|---|---|
| Já existe um pasto ativo com este nome | Nome repetido |
| A capacidade não pode ser menor que a ocupação atual (`<n>` animais) | Reduzir a capacidade abaixo da ocupação |
| O pasto possui `<n>` animal(is) alocado(s); transfira-os antes de inativar | Inativar pasto ocupado |
| Capacidade insuficiente no pasto `<nome>`: `<v>` vaga(s) para `<n>` animal(is). Nenhum animal foi movimentado. | Movimentação acima das vagas |
| Bovino `<id>` já está no pasto `<nome>` | Destino igual ao pasto atual |
| O pasto `<nome>` está inativo e não pode receber animais | Destino inativo |
| Bovino `<id>`: somente animais ativos e vivos podem ser movimentados | Animal inativo, vendido ou morto |
| Bovino `<id>`: data da movimentação anterior ao nascimento | Data inválida |
| Somente a última movimentação do animal pode ser estornada | Estorno fora de ordem |
| Esta movimentação já foi estornada | Estorno repetido |
| Estornos e posições migradas da V3 não podem ser estornados | Estorno de estorno/migração |

### Vacinas, vacinações, medicamentos e manejo

| Mensagem | Condição |
|---|---|
| Já existe uma vacina ativa com este nome / Já existe um medicamento ativo com este nome | Nome repetido entre os cadastros ativos (cadastro ou edição) |
| Já existe uma vacina ativa com este nome; renomeie antes de reativar (idem medicamento) | Reativar um cadastro cujo nome já está em uso por outro ativo |
| A idade mínima não pode ser maior que a idade máxima | Cadastro do tipo de vacina |
| Vacina de dose única não possui periodicidade de reforço | Dose única + reforço |
| A vacina `<nome>` está inativa | Aplicar/agendar vacina inativa |
| `<vacina>` é indicada somente para `<sexo>`; o bovino `<id>` é `<sexo>` | Sexo incompatível |
| `<vacina>` exige idade mínima de `<n>` meses; o bovino `<id>` terá `<m>` meses em `<data>` | Animal jovem demais |
| `<vacina>` é indicada até `<n>` meses de idade; o bovino `<id>` terá `<m>` meses em `<data>` | Animal velho demais |
| `<vacina>` é dose única e já foi aplicada no bovino `<id>` em `<data>` | Segunda dose de dose única |
| Intervalo mínimo entre doses de `<vacina>` é de `<n>` dias: o bovino `<id>` recebeu dose em `<data>` (próxima permitida a partir de `<data>`) | Dose cedo demais |
| Aplicação de `<vacina>` já registrada para o bovino `<id>` em `<data>` | Aplicação duplicada |
| Bovino `<id>` já possui agendamento pendente de `<vacina>` | Segundo agendamento |
| Bovino `<id>`: somente animais ativos e vivos podem ser vacinados | Animal inativo, vendido ou morto |
| Somente agendamentos pendentes podem receber aplicação / ser cancelados; aplicações devem ser anuladas | Estado incompatível |
| Somente aplicações registradas podem ser anuladas | Anular algo não aplicado |
| O medicamento `<nome>` está inativo | Manejo com medicamento inativo |
| Informe a unidade da dose | Dose sem unidade |
| A data do manejo não pode ser anterior ao nascimento / é posterior à baixa (venda ou morte) do animal | Data inválida |
| Bovino `<id>`: cadastro inativo não recebe manejo | Bovino inativo |
| O manejo já foi anulado | Anulação repetida |

### Equipe, permissões e atividades

| Mensagem | Condição |
|---|---|
| CPF já cadastrado nesta propriedade | CPF repetido |
| Funcionário com acesso ao sistema precisa de e-mail / Informe o e-mail para conceder acesso ao sistema | Acesso sem e-mail |
| O funcionário já possui acesso ao sistema / não possui acesso ao sistema | Conceder/revogar repetido |
| Não é possível revogar o próprio acesso / inativar o próprio cadastro / inativar o próprio usuário | Ação sobre a própria conta |
| Funcionário inativo: reative o cadastro antes de conceder acesso | Funcionário inativo |
| Conceda o acesso ao sistema antes de enviar o convite | Convite sem acesso |
| O funcionário já criou a conta de acesso | Reenviar convite após o aceite |
| O convite já foi utilizado ou cancelado | Cancelar convite usado |
| A permissão `<código>` é exclusiva do gerente | Delegar `equipe.gerenciar`, `fazenda.gerenciar`, `auditoria.consultar` ou `bovinos.retificar` |
| Permissão desconhecida: `<código>` | Código inexistente |
| Permissões só se aplicam a funcionários com acesso ao sistema | Permissão para quem não tem conta |
| O gerente possui todas as permissões; permissões específicas valem só para funcionários | Permissões para o gerente |
| A fazenda precisa de ao menos um gerente ativo | (trigger) inativar o último gerente |
| A data de encerramento não pode ser anterior à data de início | Datas do funcionário |
| `<Responsável / Funcionário executor>` inexistente ou inativo | Atividade com funcionário inválido |
| Somente o responsável ou quem distribui atividades pode concluí-la | Concluir atividade de outra pessoa |
| Somente quem distribui atividades pode indicar outro executor | Executor diferente sem `atividades.cadastrar` |
| A atividade já foi concluída ou cancelada | Ação sobre atividade encerrada |
| Bovino `<id>`: atividades só para animais ativos e vivos / O pasto `<nome>` está inativo | Vínculo inválido |
| Não foi possível enviar o e-mail do convite. Verifique a configuração de SMTP. (HTTP 502) | SMTP configurado, mas o envio falhou; o convite gerado é cancelado e pode ser reenviado depois |

## 4.1 Convite de funcionário (tela "Funcionário cadastrado")

| Mensagem | Condição |
|---|---|
| SMTP não configurado: entregue o código ao funcionário para que ele crie a senha na tela "Entrar com convite". (com código, link de aceite e validade) | Cadastro ou concessão de acesso sem SMTP |
| Convite enviado para `<e-mail>`. | Cadastro ou concessão de acesso com SMTP |

## 5. Mensagens das regras do banco (triggers)

O banco tem 122 triggers. São uma segunda barreira: normalmente o serviço recusa antes com uma mensagem mais detalhada. Quando um trigger atua, a mensagem abaixo chega ao usuário como erro 400 ou 409.

O anexo B lista todas.


## Anexo A — Catálogo bruto das mensagens do backend

Extraído por análise sintática (`ast`) de todas as chamadas `Erro*(...)` em `backend/v4/gestao`, com o arquivo de origem. Textos iniciados por `f'` são modelos com partes variáveis; `MSG_*` são constantes (`MSG_CREDENCIAIS` = "E-mail ou senha inválidos", `MSG_SESSAO` = "Sessão inválida ou expirada. Entre novamente.", `MSG_FAZENDA_INATIVA`, `MSG_PASTO_NO_CADASTRO`, `MSG_PASTO_NA_EDICAO` — ver seção 4). `ErroConfiguracao` ocorre só na inicialização do servidor (banco da V3 ou de versão desconhecida) e não chega ao usuário.

### ErroAutenticacao (HTTP 401)
- Fazenda inativa. Procure o gerente da fazenda.   [autenticacao.py]
- MSG_CREDENCIAIS   [autenticacao.py]
- MSG_SESSAO   [autenticacao.py]
- Usuário inativo. Procure o gerente da fazenda.   [autenticacao.py]

### ErroConfiguracao (HTTP início)
- As regras de integridade (triggers) não estão instaladas neste banco.   [banco.py]
- Banco em formato desconhecido ou de versão anterior; nada foi alterado.   [banco.py]
- O arquivo informado é um banco da V3. Ele não será alterado. Execute a migração autorizada (migrar_v3_para_v4.py) e aponte GB_DB_PATH para o banco gerado.   [banco.py]
- f'Versão de schema não suportada: {versao}'   [banco.py]

### ErroConflito (HTTP 409)
- A atividade já foi concluída ou cancelada   [atividades.py]
- A data do manejo é posterior à baixa (venda ou morte) do animal   [sanidade.py]
- A fazenda deste convite está inativa   [autenticacao.py]
- A fazenda já está ativa   [equipe.py]
- CPF já cadastrado nesta propriedade   [equipe.py]
- Cadastro inativo: reative o bovino antes de editar   [rebanho.py]
- Cadastro inativo: reative o bovino antes de registrar a baixa   [rebanho.py]
- Cadastro inativo: reative o funcionário antes de editar   [equipe.py]
- Cadastro inativo: reative-o antes de editar   [sanidade.py]
- Conceda o acesso ao sistema antes de enviar o convite   [equipe.py]
- Desfazer venda ou morte exige retificação autorizada pelo gerente (POST /api/v4/bovinos/{id}/retificacoes)   [compat_v3.py]
- E-mail já cadastrado   [autenticacao.py]
- E-mail já cadastrado   [equipe.py]
- Esta movimentação já foi estornada   [pastos.py]
- Estornos e posições migradas da V3 não podem ser estornados   [pastos.py]
- Funcionário inativo: reative o cadastro antes de conceder acesso   [equipe.py]
- Identificação já cadastrada nesta propriedade   [rebanho.py]
- Já existe outro pasto ativo com este nome; renomeie-o antes de reativar   [pastos.py]
- Já existe um pasto ativo com este nome   [pastos.py]
- MSG_FAZENDA_INATIVA   [modelos.py]
- MSG_PASTO_NA_EDICAO   [compat_v3.py]
- Não é possível inativar o próprio cadastro   [equipe.py]
- Não é possível inativar o próprio usuário   [equipe.py]
- Não é possível revogar o próprio acesso   [equipe.py]
- O bovino está vivo; para registrar venda ou morte use a operação de baixa   [rebanho.py]
- O bovino já está ativo   [rebanho.py]
- O bovino já está inativo   [rebanho.py]
- O bovino já possui baixa registrada; para corrigi-la use a retificação autorizada   [rebanho.py]
- O cadastro já está ativo   [sanidade.py]
- O cadastro já está inativo   [sanidade.py]
- O convite já foi utilizado ou cancelado   [equipe.py]
- O e-mail de uma conta de acesso já criada não pode ser alterado   [equipe.py]
- O funcionário já criou a conta de acesso   [equipe.py]
- O funcionário já está ativo   [equipe.py]
- O funcionário já está inativo   [equipe.py]
- O funcionário já possui acesso ao sistema   [equipe.py]
- O funcionário não possui acesso ao sistema   [equipe.py]
- O gerente possui todas as permissões; permissões específicas valem só para funcionários   [equipe.py]
- O manejo já foi anulado   [sanidade.py]
- O pasto já está ativo   [pastos.py]
- O pasto já está inativo   [pastos.py]
- O usuário já está ativo   [equipe.py]
- O usuário já está inativo   [equipe.py]
- O valor novo é igual ao atual   [rebanho.py]
- O valor novo é igual ao atual (sem distinção de maiúsculas e minúsculas)   [rebanho.py]
- Pasto inativo: reative-o antes de editar   [pastos.py]
- Somente a última movimentação do animal pode ser estornada   [pastos.py]
- Somente agendamentos pendentes podem receber aplicação   [sanidade.py]
- Somente agendamentos pendentes podem ser cancelados; aplicações devem ser anuladas   [sanidade.py]
- Somente aplicações registradas podem ser anuladas   [sanidade.py]
- Use as operações de inativar e reativar o cadastro   [compat_v3.py]
- f"A vacina {tipo['nome']} está inativa"   [sanidade.py]
- f"Bovino {b['identificacao']} já está no pasto {destino['nome']}"   [pastos.py]
- f"Bovino {b['identificacao']} já possui agendamento pendente de {tipo['nome']}"   [sanidade.py]
- f"Bovino {b['identificacao']}: atividades só para animais ativos e vivos"   [atividades.py]
- f"Bovino {b['identificacao']}: cadastro inativo não recebe manejo"   [sanidade.py]
- f"Bovino {b['identificacao']}: somente animais ativos e vivos podem ser movimentados"   [pastos.py]
- f"Bovino {b['identificacao']}: somente animais ativos e vivos podem ser vacinados"   [sanidade.py]
- f"Capacidade insuficiente no pasto {destino['nome']}: {max(vagas, 0)} vaga(s) para {len(selecionados)} animal(is). Nenhum animal foi movimentado."   [pastos.py]
- f"O medicamento {med['nome']} está inativo"   [sanidade.py]
- f"O pasto {destino['nome']} está inativo e não pode receber animais"   [pastos.py]
- f"O pasto {p['nome']} está inativo"   [atividades.py]
- f"{nome} exige idade mínima de {tipo['idade_minima_meses']} meses; o bovino {ident} terá {meses} meses em {tempo.formatar_data(data)}"   [sanidade.py]
- f"{nome} é indicada até {tipo['idade_maxima_meses']} meses de idade; o bovino {ident} terá {meses} meses em {tempo.formatar_data(data)}"   [sanidade.py]
- f"{nome} é indicada somente para {alvo}; o bovino {ident} é {b['sexo'].lower()}"   [sanidade.py]
- f'A capacidade não pode ser menor que a ocupação atual ({ocupacao} animais)'   [pastos.py]
- f'A permissão {codigo} é exclusiva do gerente'   [equipe.py]
- f'Aplicação de {nome} já registrada para o bovino {ident} em {tempo.formatar_data(data)}'   [sanidade.py]
- f'Intervalo mínimo entre doses de {nome} é de {minimo} dias: o bovino {ident} recebeu dose em {tempo.formatar_data(anterior)} (próxima permitida a partir de {tempo.formatar_data(liberada)})'   [sanidade.py]
- f'Já existe {self.nome_unico} com este nome'   [sanidade.py]  (nome_unico = 'uma vacina ativa' / 'um medicamento ativo')
- f'Já existe {self.nome_unico} com este nome; renomeie antes de reativar'   [sanidade.py]
- f'O pasto possui {ocupacao} animal(is) alocado(s); transfira-os antes de inativar'   [pastos.py]
- f'{nome} é dose única e já foi aplicada no bovino {ident} em {tempo.formatar_data(aplicadas[0])}'   [sanidade.py]
- f'{rotulo} inexistente ou inativo'   [atividades.py]
- mensagem   [erros.py]

### ErroCorpoGrande (HTTP 413)
- f'Requisição muito grande (máximo de {limite // 1024} KB)'   [servidor_http.py]

### ErroIndisponivel (HTTP 503)
- Banco de dados ocupado; tente novamente em instantes   [erros.py]

### ErroMetodo (HTTP 405)
- Exclusão definitiva não é permitida. Utilize a inativação, o cancelamento ou a anulação.   [rotas.py]
- Método não permitido para este endereço   [rotas.py]

### ErroMuitasTentativas (HTTP 429)
- f'Muitas tentativas de login sem sucesso. Aguarde {c.login_janela_minutos} minutos e tente novamente.'   [autenticacao.py]

### ErroNaoEncontrado (HTTP 404)
- Atividade não encontrada   [atividades.py]
- Bovino não encontrado   [atividades.py]
- Bovino não encontrado   [repositorios.py]
- Bovino não encontrado   [sanidade.py]
- Convite não encontrado   [equipe.py]
- Endereço da API não encontrado   [rotas.py]
- Funcionário não encontrado   [repositorios.py]
- Manejo não encontrado   [sanidade.py]
- Medicamento não encontrado   [sanidade.py]
- Movimentação não encontrada   [pastos.py]
- Notificação não encontrada   [notificacoes.py]
- Pasto de destino não encontrado   [pastos.py]
- Pasto não encontrado   [atividades.py]
- Tipo de vacina não encontrado   [sanidade.py]
- Usuário não encontrado   [repositorios.py]
- Usuário sem cadastro de funcionário   [equipe.py]
- Vacinação não encontrada   [repositorios.py]
- f'Bovino não encontrado: {bovino_id}'   [pastos.py]
- f'Bovino não encontrado: {bovino_id}'   [sanidade.py]
- f'Bovino não encontrado: {identificacao}'   [compat_v3.py]
- f'{self.rotulo} não encontrado'   [repositorios.py]

### ErroPermissao (HTTP 403)
- Somente o responsável ou quem distribui atividades pode concluí-la   [atividades.py]
- Somente quem distribui atividades pode indicar outro executor   [atividades.py]

### ErroServicoExterno (HTTP 502)
- msg   [equipe.py]

### ErroTipoConteudo (HTTP 415)
- Envie os dados em JSON (Content-Type: application/json)   [servidor_http.py]

### ErroValidacao (HTTP 400)
- A data da baixa não pode ser anterior ao nascimento   [rebanho.py]
- A data de encerramento não pode ser anterior à data de início   [equipe.py]
- A data de nascimento não pode ser posterior à data da baixa   [rebanho.py]
- A data do manejo não pode ser anterior ao nascimento   [sanidade.py]
- A edição de pasto deve usar PATCH /api/v4/pastos/{id}   [compat_v3.py]
- A edição de vacina deve usar PATCH /api/v4/tipos-vacina/{id}   [compat_v3.py]
- A idade mínima não pode ser maior que a idade máxima   [sanidade.py]
- Animal inválido   [compat_v3.py]
- Condição inválida; use VIVO, VENDIDO ou MORTO   [rebanho.py]
- Content-Length inválido   [servidor_http.py]
- Convite inválido ou expirado   [autenticacao.py]
- Envio fragmentado (chunked) não é suportado; informe Content-Length   [servidor_http.py]
- Funcionário com acesso ao sistema precisa de e-mail   [equipe.py]
- Informe a unidade da dose   [sanidade.py]
- Informe o e-mail para conceder acesso ao sistema   [equipe.py]
- Informe o funcionário ou o e-mail do convite   [equipe.py]
- JSON inválido   [servidor_http.py]
- MSG_PASTO_NO_CADASTRO   [compat_v3.py]
- Nenhum campo informado para alteração   [validacao.py]
- O corpo da requisição deve ser um objeto JSON   [servidor_http.py]
- O corpo da requisição deve ser um objeto JSON   [validacao.py]
- Operação inválida   [compat_v3.py]
- Permissões só se aplicam a funcionários com acesso ao sistema   [equipe.py]
- Responsável inválido   [compat_v3.py]
- Seleção inválida   [compat_v3.py]
- Seleção inválida: itens repetidos   [compat_v3.py]
- Senha atual incorreta   [autenticacao.py]
- Sexo indicado: use Fêmea, Macho ou Ambos   [compat_v3.py]
- Situação inválida   [compat_v3.py]
- Tarefa inválida   [compat_v3.py]
- Tipo inválido   [compat_v3.py]
- Todo bovino novo é cadastrado ativo e na condição Vivo   [compat_v3.py]
- Vacina de dose única não possui periodicidade de reforço   [sanidade.py]
- Vacina inválida ou inativa   [compat_v3.py]
- f"Bovino {b['identificacao']}: data da movimentação anterior ao nascimento"   [pastos.py]
- f'Bovino {ident}: data anterior ao nascimento'   [sanidade.py]
- f'Campo não permitido nesta operação: {chave}'   [compat_v3.py]
- f'Campo não permitido nesta operação: {chave}'   [validacao.py]
- f'Formato inválido: "{rotulo}" deve ser um objeto'   [compat_v3.py]
- f'Informe o campo "{campo.rotulo}"'   [validacao.py]
- f'Parâmetro de consulta não permitido: {chave}'   [rotas.py]
- f'Permissão desconhecida: {codigo}'   [equipe.py]
- f'{self.rotulo}: {texto}'   [validacao.py]
- self.proibidos[chave]   [validacao.py]

## Anexo B — Mensagens dos triggers do banco (75 textos distintos)

- A capacidade não pode ser menor que a quantidade de animais alocados
- A conta de acesso vinculada ao funcionário não pode ser trocada
- A data da baixa não pode ser posterior à data atual
- A data da movimentação não pode ser posterior à data atual
- A data de execução não pode ser futura
- A data de nascimento não pode ser posterior à data atual
- A fazenda precisa de ao menos um gerente ativo
- A identificação do bovino só pode ser corrigida por retificação autorizada
- A retificação deve referenciar um manejo ANULADO do mesmo animal
- A retificação deve referenciar uma aplicação ANULADA do mesmo animal e vacina
- Animal, vacina, origem e autoria da vacinação são imutáveis
- Aplicação registrada não pode ser editada; anule e lance uma retificação
- Atividade concluída ou cancelada é imutável
- Atividade nova deve ser pendente ou já realizada
- Auditoria é imutável
- Bovino com cadastro inativo não recebe manejo
- Capacidade do pasto de destino excedida
- Conceda o acesso ao sistema pelo cadastro do funcionário
- Condição de destino inválida
- Data de aplicação futura
- Data de manejo futura
- Esta permissão é exclusiva do gerente e não pode ser concedida
- Exclusão definitiva proibida
- Exclusão definitiva proibida: anule o manejo
- Exclusão definitiva proibida: cancele a atividade
- Exclusão definitiva proibida: cancele o agendamento ou anule a aplicação
- Exclusão definitiva proibida: cancele o convite
- Exclusão definitiva proibida: estorne a movimentação
- Exclusão definitiva proibida: inative a fazenda
- Exclusão definitiva proibida: inative o bovino ou registre a baixa
- Exclusão definitiva proibida: inative o funcionário
- Exclusão definitiva proibida: inative o medicamento
- Exclusão definitiva proibida: inative o pasto
- Exclusão definitiva proibida: inative o tipo de vacina
- Exclusão definitiva proibida: inative o usuário
- Exclusão definitiva proibida: notificações são resolvidas, não apagadas
- Exclusão definitiva proibida: revogue a permissão
- Existe agendamento pendente para esta vacina; registre a aplicação nele
- Fonte de dados inválida
- Funcionário executor inexistente ou inativo
- Funcionário, fazenda e permissão são imutáveis
- Histórico é imutável
- Identificador e fazenda são imutáveis
- Identificador imutável
- Informe identificação, sexo, raça, nascimento, peso e usuário responsável
- Informe o usuário responsável
- Informe o usuário responsável pela alteração
- Legado da V3 é imutável
- Leitura de notificação é imutável
- Manejo novo deve ter status REGISTRADO
- Manejo registrado não pode ser editado; apenas anulado com motivo
- Medicamento inativo
- Movimentação é imutável: registre um estorno
- Notificação resolvida ou identidade da notificação é imutável
- Nova vacinação deve ser PENDENTE (agendamento) ou APLICADA
- O estorno deve devolver o animal exatamente à posição anterior
- O gerente possui todas as permissões; permissões específicas valem só para funcionários
- O pasto de origem não corresponde à posição atual do animal
- O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos
- O pasto possui animais alocados; transfira-os antes de inativar
- Pasto de destino inexistente ou inativo
- Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial
- Relatório de migração é imutável
- Responsável inexistente ou inativo
- Retificação deve ser autorizada por gerente ativo da mesma fazenda
- Retificação é imutável
- Somente a última movimentação do animal pode ser estornada
- Somente bovino ativo e vivo pode receber aplicação
- Somente bovino ativo e vivo pode ser movimentado
- Somente bovino ativo e vivo pode ser vacinado
- Tipo de vacina inativo
- Todo bovino novo deve ser cadastrado ativo e na condição VIVO
- Transição de status de vacinação não permitida
- Valor anterior da retificação não confere com o registro atual
- Venda ou morte só pode ser desfeita por retificação autorizada pelo gerente
