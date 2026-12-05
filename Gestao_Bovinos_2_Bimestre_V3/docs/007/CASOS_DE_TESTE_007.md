# Casos de teste do documento 007 (capítulo 7)

Executados em **04/12/2026** na versão deste repositório (frontend `frontend/dist` + `backend/v4`), com banco temporário e dados fictícios equivalentes aos de `scripts/popular_dados_demo.py`. As ações foram feitas na interface (Google Chrome em português) por um roteiro automatizado; CT-03, CT-10, CT-18 e CT-19 também foram conferidos direto na API.

Resultado: **19 de 19 aprovados**. Na mesma data, os testes automatizados do backend (`python -m unittest discover -s testes` em `backend/v4`) tiveram **108 de 108 aprovados**.

Os códigos de mensagem (MSGS, MSGC, MSGE, MSGI) são os da seção 5.2 do documento 007; veja `MENSAGENS_007.md`.

## UC-01 Gerenciar Bovinos

| ID | Cenário | Resultado esperado | Resultado obtido | Situação |
|---|---|---|---|---|
| CT-01 | Com o gerente autenticado, abrir "+ Novo bovino", preencher identificação 101, marca, sexo, raça, nascimento 10/02/2025 e peso 250 e clicar em "Salvar". | MSGS-01 e abertura da ficha do bovino. | MSGS-01 "Bovino cadastrado com sucesso. Ele está pendente de alocação." e ficha aberta. | Aprovado |
| CT-02 | Abrir "+ Novo bovino" e clicar em "Salvar" sem preencher nada. | MSGE-96 no primeiro campo vazio; nada é gravado. | MSGE-96 "Preencha este campo." no campo Identificação. | Aprovado |
| CT-03 | Preencher o cadastro com nascimento 10/01/2027 e clicar em "Salvar". | MSGE-98 junto ao campo; nada é gravado. | MSGE-98 "O valor deve ser 04/12/2026 ou anterior."; pela API, MSGE-03 (HTTP 400). | Aprovado |
| CT-04 | Preencher o cadastro com a identificação 001, já existente, e clicar em "Salvar". | MSGE-35; nada é gravado. | MSGE-35 "Identificação já cadastrada nesta propriedade". | Aprovado |
| CT-05 | Na pesquisa de bovinos, informar 999 e clicar em "Pesquisar". | MSGE-12. | MSGE-12 "Nenhum bovino encontrado com esses critérios.". | Aprovado |
| CT-06 | Abrir a ficha do bovino 101, clicar em "Editar", alterar o peso para 260 e salvar. | MSGS-02. | MSGS-02 "Dados atualizados.". | Aprovado |
| CT-07 | Na ficha do bovino 101, clicar em "Registrar venda", informar data 03/12/2026 e motivo e confirmar. | MSGC-01 e depois MSGS-03. | Diálogo MSGC-01 exibido; MSGS-03 "Venda registrada.". | Aprovado |

## UC-04 Movimentar Bovinos

| ID | Cenário | Resultado esperado | Resultado obtido | Situação |
|---|---|---|---|---|
| CT-08 | Pesquisar, marcar os bovinos 004 e 006, escolher o Piquete Maternidade, informar data e motivo e clicar em "Movimentar 2 bovino(s)". | MSGS-10. | MSGS-10 "2 bovino(s) movimentado(s) para Piquete Maternidade.". | Aprovado |
| CT-09 | Marcar o bovino 001, escolher o destino e a data, deixar o motivo em branco e clicar em "Movimentar". | MSGE-96; nada é gravado. | MSGE-96 "Preencha este campo." no campo Motivo. | Aprovado |
| CT-10 | Marcar 5 bovinos e escolher o Pasto da Serra, que tem 4 vagas. | MSGE-99 e botão desabilitado; pela API, MSGE-48. | MSGE-99 "5 bovino(s) entrando · 4 vaga(s) disponível(is) — capacidade insuficiente." e botão desabilitado; pela API, MSGE-48 (HTTP 409) e nenhum animal movimentado. | Aprovado |

## UC-05 Gerenciar Vacinações

| ID | Cenário | Resultado esperado | Resultado obtido | Situação |
|---|---|---|---|---|
| CT-11 | Escolher "Aplicação direta", marcar os bovinos 001 e 002, escolher Raiva, data 03/12/2026, e clicar em "Registrar aplicação (2)". | MSGS-11. | MSGS-11 "2 aplicação(ões) registrada(s).". | Aprovado |
| CT-12 | Aplicar Brucelose (indicada para fêmeas) no bovino 001, que é macho. | MSGE-61; nada é gravado. | MSGE-61 "Brucelose é indicada somente para fêmeas; o bovino 001 é macho". | Aprovado |
| CT-13 | Repetir a aplicação de Raiva no bovino 001 na mesma data. | MSGE-66; nada é gravado. | MSGE-66 "Aplicação de Raiva já registrada para o bovino 001 em 03/12/2026". | Aprovado |

## UC-07 Gerenciar Funcionários e Permissões

| ID | Cenário | Resultado esperado | Resultado obtido | Situação |
|---|---|---|---|---|
| CT-14 | Cadastrar o funcionário Antônio Ribeiro sem acesso ao sistema. | Funcionário gravado e tela do funcionário aberta. | Tela do funcionário "Antônio Ribeiro" aberta (sem mensagem). | Aprovado |
| CT-15 | Cadastrar funcionário com CPF 111.111.111-11. | MSGE-27; nada é gravado. | MSGE-27 "CPF: inválido"; permanece na tela de cadastro. | Aprovado |
| CT-16 | Cadastrar funcionário com acesso e o e-mail gerente@exemplo.com, já usado. | MSGE-19; nada é gravado. | MSGE-19 "E-mail já cadastrado"; permanece na tela de cadastro. | Aprovado |
| CT-17 | Cadastrar funcionário com acesso e e-mail novo, sem SMTP configurado. | MSGS-22 com o código do convite. | Tela "Funcionário cadastrado" com MSGS-22, código, link de aceite e validade de 48 horas. | Aprovado |
| CT-18 | Com o convite, criar a senha do funcionário e, com a conta dele (sem a permissão bovinos.cadastrar), tentar cadastrar um bovino pela API. | MSGE-22 (HTTP 403). | MSGE-22 "Você não tem permissão para realizar esta operação" (HTTP 403). | Aprovado |
| CT-19 | Com a mesma conta, registrar um manejo, para o qual o funcionário tem permissão. | Operação aceita. | Manejo gravado (HTTP 200). | Aprovado |
