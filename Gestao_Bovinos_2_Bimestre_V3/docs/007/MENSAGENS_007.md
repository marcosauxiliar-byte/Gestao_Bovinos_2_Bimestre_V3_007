# Mensagens do sistema com os códigos do documento 007

Mesma numeração da seção 5.2 do documento 007. Os textos são os exatos do código (veja também `docs/v4/banca/09_MENSAGENS_SISTEMA.md`). Valores entre `<` e `>` são preenchidos com os dados da operação; nas mensagens do servidor, o número inicial é o código HTTP.

## MSGS — Sucesso

| Código | Mensagem | Quando é exibida |
|---|---|---|
| MSGS-01 | Bovino cadastrado com sucesso. Ele está pendente de alocação. – Novo bovino / Salvar | Bovino criado (abre a ficha) |
| MSGS-02 | Dados atualizados. – Ficha / Salvar alterações | Edição do bovino aceita |
| MSGS-03 | Venda registrada. / Morte registrada. – Ficha / Confirmar venda / morte | Baixa registrada |
| MSGS-04 | Cadastro inativado. / Cadastro reativado. – Ficha do bovino; Tipos de vacina; Medicamentos | Inativação / reativação aceita |
| MSGS-05 | Retificação registrada. – Ficha / Retificar | Retificação do gerente gravada |
| MSGS-06 | Pasto cadastrado. / Pasto atualizado. / Pasto inativado. – Pastos | Operação aceita 68 Capítulo 5. Projeto |
| MSGS-07 | Pasto <nome> reativado. – Pastos / Reativar | Reativação aceita |
| MSGS-08 | <nome> reativado. – Tipos de vacina / Medicamentos / Reativar | Reativação aceita |
| MSGS-09 | Cadastro realizado. / Cadastro atualizado. – Tipos de vacina, Medicamentos, Funcionário (editar) | Operação aceita |
| MSGS-10 | <N> bovino(s) movimentado(s) para <pasto>. – Movimentação de pastos | Movimentação atômica concluída |
| MSGS-11 | <N> aplicação(ões) registrada(s). / <N> agendamento(s) criado(s). – Vacinações / Vacinar / agendar | Lançamento coletivo aceito |
| MSGS-12 | Aplicação registrada. / Agendamento cancelado. / Aplicação anulada. – Vacinações (diálogos) | Operação aceita |
| MSGS-13 | Manejo registrado. / Manejo anulado. – Manejo; ficha | Operação aceita |
| MSGS-14 | Atividade distribuída. / Atividade registrada como realizada. – Atividades | Criação aceita |
| MSGS-15 | Atividade concluída. / Atividade cancelada. – Atividades (diálogos) | Operação aceita |
| MSGS-16 | Funcionário inativado. / Funcionário reativado. – Funcionário | Operação aceita |
| MSGS-17 | Acesso concedido. / Acesso revogado. – Funcionário | Operação aceita |
| MSGS-18 | Novo convite gerado. – Funcionário / Reenviar convite | Novo código gerado (o anterior é cancelado) |
| MSGS-19 | Permissões salvas. O efeito é imediato. – Funcionário / Salvar permissões | Alterações gravadas |
| MSGS-20 | Senha alterada. As outras sessões abertas foram encerradas. – Configurações / Alterar senha | Senha trocada |
| MSGS-21 | Dados da propriedade atualizados. – Configurações / Salvar nome | Nome da fazenda alterado |
| MSGS-22 | SMTP não configurado: entregue o código ao funcionário para que ele crie a senha na tela "Entrar com convite". Código de convite: <código>. Link de aceite: <link>. Válido até <data e hora>. | Cadastro ou concessão de acesso sem SMTP configurado; a tela "Funcionário cadastrado" exibe o código |
| MSGS-23 | Convite enviado para <e-mail>. | Cadastro ou concessão de acesso com SMTP configurado |

## MSGC — Confirmação

| Código | Mensagem | Quando é exibida |
|---|---|---|
| MSGC-01 | Registrar venda / Registrar morte – "O bovino <id> sairá do pasto e do rebanho ativo. A operação fica registrada no histórico e só pode ser desfeita por retificação autorizada pelo gerente."+ Data + Motivo | Confirmar venda / Confirmar morte |
| MSGC-02 | Inativar cadastro – Motivo | Inativar 69 Capítulo 5. Projeto |
| MSGC-03 | Retificação autorizada – "Correção excepcional, registrada em auditoria com valor anterior, valor novo e motivo."+ Campo, Valor novo, Motivo (maior ou igual a 10) | Retificar |
| MSGC-04 | Inativar pasto <nome> – Motivo | Inativar |
| MSGC-05 | Inativar <nome> (vacina/medicamento) – Motivo | Inativar |
| MSGC-06 | Estornar movimentação – Motivo | Estornar |
| MSGC-07 | Aplicar <vacina> em <bovino> – Data de aplicação, dose, lote | Registrar aplicação |
| MSGC-08 | Cancelar agendamento – Motivo | Cancelar agendamento |
| MSGC-09 | Anular aplicação – Motivo | Anular |
| MSGC-10 | Anular manejo – Motivo | Anular |
| MSGC-11 | Concluir atividade – descrição da atividade + Executada por, Data, Observação | Concluir |
| MSGC-12 | Cancelar atividade – Motivo | Cancelar atividade |
| MSGC-13 | Inativar <funcionário> – "O acesso ao sistema também é encerrado. O histórico de atividades é preservado."+ Motivo, Data de encerramento | Inativar |
| MSGC-14 | Revogar acesso ao sistema – Motivo | Revogar acesso |
| MSGC-15 | Conceder acesso ao sistema – "Será enviado um convite para o funcionário criar a senha. Ajuste as permissões depois de conceder."(ou "A conta anterior será reativada com a mesma senha.") + E-mail | Conceder acesso |

## MSGE — Erro

| Código | Mensagem | Quando é exibida |
|---|---|---|
| MSGE-01 | A confirmação da senha não confere. | Cadastro/convite: senha diferente de confirmação |
| MSGE-02 | A confirmação da nova senha não confere. | Configurações: nova senha diferente de confirmação |
| MSGE-03 | A data de nascimento não pode ser futura. | Bovino: nascimento depois de hoje |
| MSGE-04 | Selecione ao menos um bovino. | Movimentação ou vacinação coletiva sem seleção |
| MSGE-05 | Nenhuma alteração para salvar. | Salvar permissões sem mudança |
| MSGE-06 | Nenhum tipo de vacina ativo. Cadastre em Tipos de vacina antes de registrar vacinações. | Vacinações sem vacina ativa 70 Capítulo 5. Projeto |
| MSGE-07 | Nenhum medicamento ativo cadastrado | Manejo de medicamento/vermífugo sem medicamentos |
| MSGE-08 | Sua sessão foi encerrada. Entre novamente. | O servidor respondeu 401 (sessão revogada ou expirada) |
| MSGE-09 | Acesso não autorizado | Rota aberta sem a permissão exigida |
| MSGE-10 | Página não encontrada / Bovino não encontrado. / Funcionário não encontrado. | Endereço ou registro inexistente (ou de outra fazenda) |
| MSGE-11 | <n> já está(ão) neste pasto (serão recusados) | Aviso antes de movimentar animais que já estão no destino |
| MSGE-12 | Pesquise ou aplique um filtro para listar os bovinos. / Nenhum bovino encontrado com esses critérios. | Pesquisa sem filtro ou sem resultado |
| MSGE-13 | 401 – E-mail ou senha inválidos | Login com e-mail inexistente ou senha errada (mesma mensagem nos dois casos) |
| MSGE-14 | 401 – Sessão inválida ou expirada. Entre novamente. | Token ausente, expirado ou revogado |
| MSGE-15 | 401 – Usuário inativo. Procure o gerente da fazenda. | Login de conta inativada |
| MSGE-16 | 401 – Fazenda inativa. Procure o gerente da fazenda. | Login de funcionário com a fazenda inativa |
| MSGE-17 | 429 – Muitas tentativas de login sem sucesso. Aguarde 15 minutos e tente novamente. | 5 falhas por e-mail ou 30 por IP em 15 min (com o cabeçalho Retry-After) |
| MSGE-18 | 400 – Convite inválido ou expirado | Código errado, usado, cancelado ou com mais de 48 h |
| MSGE-19 | 409 – E-mail já cadastrado | Cadastro ou convite com e-mail existente |
| MSGE-20 | 400 – Senha atual incorreta | Alterar senha |
| MSGE-21 | 400 – Senha: deve ter no mínimo 8 caracteres | Senha curta |
| MSGE-22 | 403 – Você não tem permissão para realizar esta operação | Falta a permissão exigida pelo endpoint |
| MSGE-23 | 409 – Fazenda inativa: reative a fazenda para registrar novas operações | Qualquer escrita com a fazenda inativa |
| MSGE-24 | 405 – Exclusão definitiva não é permitida. Utilize a inativação, o cancelamento ou a anulação. | Qualquer DELETE |
| MSGE-25 | 400 – Informe o campo "<rótulo>" | Campo obrigatório ausente na requisição |
| MSGE-26 | 400 – Campo não permitido nesta operação: <campo> | Campo não declarado no corpo (ex.: pasto_id no cadastro) |
| MSGE-27 | 400 – <rótulo>: <problema> | Validação de formato (ex.: "Data de nascimento: não pode ser futura", "CPF: inválido", "E-mail: formato inválido") |
| MSGE-28 | 400 – Nenhum campo informado para alteração | PATCH vazio |
| MSGE-29 | 404 – <Registro> não encontrado | Id inexistente ou de outra fazenda (o isolamento não revela a existência) 71 Capítulo 5. Projeto |
| MSGE-30 | 409 – Registro duplicado: já existe um cadastro com estes dados | Unicidade violada no banco |
| MSGE-31 | 413 – Requisição muito grande (máximo de 64 KB) | Corpo acima do limite |
| MSGE-32 | 415 – Envie os dados em JSON (Content-Type: application/json) | Corpo em outro formato |
| MSGE-33 | 503 – Banco de dados ocupado; tente novamente em instantes | Bloqueio do SQLite por mais de 10 s |
| MSGE-34 | 500 – Erro interno do servidor | Falha inesperada (o detalhe vai só para o log) |
| MSGE-35 | Identificação já cadastrada nesta propriedade | Identificação repetida |
| MSGE-36 | Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial. Ele fica pendente de alocação; use o módulo Movimentação de Pastos. | Tentativa de cadastrar com pasto (API V3 / trigger) |
| MSGE-37 | O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos | Tentativa de mudar o pasto por edição |
| MSGE-38 | Cadastro inativo: reative o bovino antes de editar | Edição de bovino inativo |
| MSGE-39 | Cadastro inativo: reative o bovino antes de registrar a baixa | Venda/morte de bovino inativo |
| MSGE-40 | O bovino já possui baixa registrada; para corrigi-la use a retificação autorizada | Segunda baixa |
| MSGE-41 | A data da baixa não pode ser anterior ao nascimento | Data inválida |
| MSGE-42 | O bovino já está inativo / O bovino já está ativo | Inativar/reativar repetido |
| MSGE-43 | O valor novo é igual ao atual | Retificação sem mudança |
| MSGE-44 | Venda ou morte só pode ser desfeita por retificação autorizada pelo gerente | (trigger) mudança direta da condição |
| MSGE-45 | Já existe um pasto ativo com este nome | Nome repetido |
| MSGE-46 | A capacidade não pode ser menor que a ocupação atual (<n> animais) | Reduzir a capacidade abaixo da ocupação |
| MSGE-47 | O pasto possui <n> animal(is) alocado(s); transfira-os antes de inativar | Inativar pasto ocupado |
| MSGE-48 | Capacidade insuficiente no pasto <nome>: <v> vaga(s) para <n> animal(is). Nenhum animal foi movimentado. | Movimentação acima das vagas |
| MSGE-49 | Bovino <id> já está no pasto <nome> | Destino igual ao pasto atual |
| MSGE-50 | O pasto <nome> está inativo e não pode receber animais | Destino inativo |
| MSGE-51 | Bovino <id>: somente animais ativos e vivos podem ser movimentados | Animal inativo, vendido ou morto |
| MSGE-52 | Bovino <id>: data da movimentação anterior ao nascimento | Data inválida |
| MSGE-53 | Somente a última movimentação do animal pode ser estornada | Estorno fora de ordem |
| MSGE-54 | Esta movimentação já foi estornada | Estorno repetido 72 Capítulo 5. Projeto |
| MSGE-55 | Estornos e posições migradas da V3 não podem ser estornados | Estorno de estorno/migração |
| MSGE-56 | Já existe uma vacina ativa com este nome / Já existe um medicamento ativo com este nome | Nome repetido entre os cadastros ativos (cadastro ou edição) |
| MSGE-57 | Já existe uma vacina ativa com este nome; renomeie antes de reativar (idem medicamento) | Reativar um cadastro cujo nome já está em uso por outro ativo |
| MSGE-58 | A idade mínima não pode ser maior que a idade máxima | Cadastro do tipo de vacina |
| MSGE-59 | Vacina de dose única não possui periodicidade de reforço | Dose única + reforço |
| MSGE-60 | A vacina <nome> está inativa | Aplicar/agendar vacina inativa |
| MSGE-61 | <vacina> é indicada somente para <sexo>; o bovino <id> é <sexo> | Sexo incompatível |
| MSGE-62 | <vacina> exige idade mínima de <n> meses; o bovino <id> terá <m> meses em <data> | Animal jovem demais |
| MSGE-63 | <vacina> é indicada até <n> meses de idade; o bovino <id> terá <m> meses em <data> | Animal velho demais |
| MSGE-64 | <vacina> é dose única e já foi aplicada no bovino <id> em <data> | Segunda dose de dose única |
| MSGE-65 | Intervalo mínimo entre doses de <vacina> é de <n> dias: o bovino <id> recebeu dose em <data> (próxima permitida a partir de <data>) | Dose cedo demais |
| MSGE-66 | Aplicação de <vacina> já registrada para o bovino <id> em <data> | Aplicação duplicada |
| MSGE-67 | Bovino <id> já possui agendamento pendente de <vacina> | Segundo agendamento |
| MSGE-68 | Bovino <id>: somente animais ativos e vivos podem ser vacinados | Animal inativo, vendido ou morto |
| MSGE-69 | Somente agendamentos pendentes podem receber aplicação / ser cancelados; aplicações devem ser anuladas | Estado incompatível |
| MSGE-70 | Somente aplicações registradas podem ser anuladas | Anular algo não aplicado |
| MSGE-71 | O medicamento <nome> está inativo | Manejo com medicamento inativo |
| MSGE-72 | Informe a unidade da dose | Dose sem unidade |
| MSGE-73 | A data do manejo não pode ser anterior ao nascimento / é posterior à baixa (venda ou morte) do animal | Data inválida |
| MSGE-74 | Bovino <id>: cadastro inativo não recebe manejo | Bovino inativo |
| MSGE-75 | O manejo já foi anulado | Anulação repetida |
| MSGE-76 | CPF já cadastrado nesta propriedade | CPF repetido |
| MSGE-77 | Funcionário com acesso ao sistema precisa de e-mail / Informe o e-mail para conceder acesso ao sistema | Acesso sem e-mail 73 Capítulo 5. Projeto |
| MSGE-78 | O funcionário já possui acesso ao sistema / não possui acesso ao sistema | Conceder/revogar repetido |
| MSGE-79 | Não é possível revogar o próprio acesso / inativar o próprio cadastro / inativar o próprio usuário | Ação sobre a própria conta |
| MSGE-80 | Funcionário inativo: reative o cadastro antes de conceder acesso | Funcionário inativo |
| MSGE-81 | Conceda o acesso ao sistema antes de enviar o convite | Convite sem acesso |
| MSGE-82 | O funcionário já criou a conta de acesso | Reenviar convite após o aceite |
| MSGE-83 | O convite já foi utilizado ou cancelado | Cancelar convite usado |
| MSGE-84 | A permissão <código> é exclusiva do gerente | Delegar equipe.gerenciar, fazenda.gerenciar, auditoria.consultar ou bovinos.retificar |
| MSGE-85 | Permissão desconhecida: <código> | Código inexistente |
| MSGE-86 | Permissões só se aplicam a funcionários com acesso ao sistema | Permissão para quem não tem conta |
| MSGE-87 | O gerente possui todas as permissões; permissões específicas valem só para funcionários | Permissões para o gerente |
| MSGE-88 | A fazenda precisa de ao menos um gerente ativo | (trigger) inativar o último gerente |
| MSGE-89 | A data de encerramento não pode ser anterior à data de início | Datas do funcionário |
| MSGE-90 | <Responsável / Funcionário executor> inexistente ou inativo | Atividade com funcionário inválido |
| MSGE-91 | Somente o responsável ou quem distribui atividades pode concluí-la | Concluir atividade de outra pessoa |
| MSGE-92 | Somente quem distribui atividades pode indicar outro executor | Executor diferente sem atividades.cadastrar |
| MSGE-93 | A atividade já foi concluída ou cancelada | Ação sobre atividade encerrada |
| MSGE-94 | Bovino <id>: atividades só para animais ativos e vivos / O pasto <nome> está inativo | Vínculo inválido |
| MSGE-95 | Não foi possível enviar o e-mail do convite. Verifique a configuração de SMTP. (HTTP 502) | SMTP configurado, mas o envio falhou; o convite gerado é cancelado e pode ser reenviado depois |
| MSGE-96 | Preencha este campo. | O ator clica em Salvar (ou no botão de confirmação) sem preencher um campo obrigatório; a mensagem aparece junto ao campo e o formulário não é enviado |
| MSGE-97 | Selecione um item da lista. | O ator clica em Salvar sem escolher uma opção obrigatória (por exemplo, Sexo, Vacina ou Pasto de destino) |
| MSGE-98 | O valor deve ser <data de hoje> ou anterior. | O ator informa data futura em campo que não a aceita (por exemplo, data de nascimento); a mensagem aparece junto ao campo e o formulário não é enviado |
| MSGE-99 | <N> bovino(s) entrando · <V> vaga(s) disponível(is) — capacidade insuficiente. | A quantidade de bovinos selecionados é maior que as vagas do pasto de destino; o botão Movimentar fica desabilitado |

## MSGI — Informação (notificações)

| Código | Título — texto | Prioridade | Quando é exibida |
|---|---|---|---|
| MSGI-01 | Vacinação atrasada: <vacina> — <N> bovino(s) com aplicação prevista para <data> ainda não vacinado(s). | Alta | Agendamento pendente com data prevista vencida. |
| MSGI-02 | Vacinação prevista: <vacina> — <N> bovino(s) com aplicação prevista para <data>. | Média | Agendamento pendente para os próximos 7 dias. |
| MSGI-03 | Reforço vencido: <vacina> — <N> bovino(s) com reforço vencido (periodicidade da vacina). | Alta | Reforço da vacina vencido. |
| MSGI-04 | Reforço próximo: <vacina> — <N> bovino(s) com reforço previsto para os próximos 7 dias. | Média | Reforço da vacina nos próximos 7 dias. |
| MSGI-05 | Bovinos pendentes de alocação — <N> bovino(s) aguarda(m) a primeira alocação em pasto. | Média | Existem bovinos ativos e vivos sem pasto. |
| MSGI-06 | Pasto lotado: <pasto> — Ocupação de <n> de <capacidade> animais; não há vagas. | Alta | Ocupação do pasto igual à capacidade. |
| MSGI-07 | Pasto quase lotado: <pasto> — Ocupação de <n> de <capacidade> animais (<p>%). | Média | Ocupação entre 90% e menos de 100%. |
| MSGI-08 | Atividade atrasada — "<descrição>" venceu em <data>. Responsável: <nome>. | Alta | Atividade pendente com prazo vencido. |
| MSGI-09 | Atividade com prazo próximo — "<descrição>" vence em <data>. Responsável: <nome>. | Média | Atividade pendente com prazo em até 3 dias. |
| MSGI-10 | Nova atividade atribuída — <gerente> atribuiu a você: "<descrição>". Prazo: <data>. | Média | Atividade distribuída a um funcionário com acesso. |
| MSGI-11 | Morte registrada: <bovino> — Morte em <data> registrada por <usuário>. Motivo: <motivo> | Alta | Registro de morte de bovino. |
| MSGI-12 | Venda registrada: <bovino> — Venda em <data> registrada por <usuário>. Motivo: <motivo> | Informativa | Registro de venda de bovino. |
| MSGI-13 | Convite pendente — <nome> (<e-mail>) ainda não aceitou o convite de acesso. | Informativa | Convite gerado e ainda não utilizado. |
| MSGI-14 | Convite expirado — O convite de acesso de <nome> (<e-mail>) expirou sem ser aceito. Reenvie ou cancele. | Média | Convite com mais de 48 horas sem uso. |
| MSGI-15 | Suas permissões foram alteradas — <gerente> alterou suas permissões de acesso: <resumo> | Média | Gerente alterou as permissões do funcionário. |
| MSGI-16 | Movimentação concluída — <bovino(s)> movimentado(s) para <pasto> por <usuário>. Motivo: <motivo> | Informativa | Movimentação registrada. |
