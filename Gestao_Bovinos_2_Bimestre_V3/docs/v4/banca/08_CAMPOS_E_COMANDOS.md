# 08 — Campos e comandos das telas

## Fontes e convenções

- **Rótulos, limites e botões:** extraídos de `frontend/src/paginas/*.tsx` e `componentes/*.tsx`, isto é, dos componentes `<Campo>`, dos botões e dos diálogos.
- **Limites do servidor:** coluna **Servidor**, vinda dos `Esquema` do backend (`07_ENDPOINTS_API.md`). O servidor valida de novo tudo o que a tela valida.
- **Obrigatoriedade:**
  - o rótulo de campo obrigatório leva `*`;
  - o navegador bloqueia o envio sem ele;
  - o servidor responde `Informe o campo "<rótulo>"`.
- **Datas:**
  - o seletor nativo exibe o formato do navegador (dd/mm/aaaa em pt-BR) e envia `AAAA-MM-DD`;
  - "hoje" é calculado no fuso de Brasília (`util/formato.ts → hoje()`).
- **Diálogos de confirmação:**
  - usam o componente `DialogoMotivo`, com o campo **Motivo** obrigatório (mínimo 3 e máximo 500 caracteres na tela; o servidor aceita até 300);
  - exceções: "Concluir atividade", "Conceder acesso" e "Aplicar vacina agendada" não pedem motivo;
  - a retificação exige no mínimo 10 caracteres;
  - os botões "Cancelar" e "✕" fecham o diálogo sem alterar nada.
- **Comportamento comum dos comandos que enviam dados:**
  - o botão mostra "Salvando…" ou "Processando…" e fica desabilitado até a resposta;
  - em caso de sucesso, aparece a mensagem verde; em caso de erro, a vermelha, com o texto devolvido pelo servidor.

## 1. Acesso (`/`, sem sessão) — `Acesso.tsx`

| Campo | Rótulo | Tipo | Obrig. | Tela | Servidor |
|---|---|---|---|---|---|
| nome | Seu nome | texto | sim | máx. 100 | máx. 100 |
| fazenda | Nome da fazenda (só no cadastro) | texto | sim | máx. 100 | máx. 100 |
| email | E-mail | e-mail | sim | máx. 254 | formato de e-mail, máx. 254 |
| senha | Senha | senha | sim | ajuda "Mínimo de 8 caracteres." | 8 a 128 caracteres |
| confirmacao | Confirme a senha | senha | sim | igual à senha | (não enviado) |
| codigo | Código de convite (só no convite) | texto | sim | preenchido pelo link `/?convite=` | máx. 100 |

| Comando | Comportamento |
|---|---|
| **Entrar** | `POST /auth/login`; abre o painel ou o primeiro módulo autorizado |
| **Cadastrar e entrar** | Cadastro do proprietário ou aceite do convite; entra em seguida |
| Sou gerente e quero cadastrar minha propriedade | Troca para o formulário de cadastro |
| Recebi um convite de funcionário | Troca para o formulário de convite |
| Já tenho conta — entrar | Volta ao login |

## 2. Estrutura comum (menu) — `Layout.tsx`

O menu lateral mostra **apenas** os itens que o usuário pode usar:

- Painel de controle
- Bovinos
- Manejo
- Vacinações
- Tipos de vacina
- Medicamentos
- Pastos
- Movimentação de pastos
- Histórico
- Funcionários (só gerente)
- Atividades
- Notificações
- Configurações

| Comando | Comportamento |
|---|---|
| ☰ (Abrir menu) | No celular ou tablet, abre e fecha o menu |
| Sino (contador) | Abre a central de notificações; o número é atualizado a cada 60 s |
| 🚪 **Sair** | Encerra a sessão no servidor e volta ao início |

## 3. Painel de controle (`/`) — `Painel.tsx`

Não tem campos. Os blocos são: **Rebanho**, **Vacinações**, **Equipe e atividades**, **Ocupação dos pastos**, **Notificações não lidas** e **Atividade recente**. Cada bloco só aparece com a permissão de consulta do módulo.

| Comando | Comportamento |
|---|---|
| Cartões de indicador (ex.: Ativos, Pendentes de alocação, Vendidos) | Abrem a lista de bovinos já filtrada |
| **Atualizar** | Recarrega os indicadores |
| + Cadastrar bovino / ✅ Distribuir atividade | Atalhos, exibidos conforme a permissão |
| Ver todas / Histórico completo | Abrem as notificações / o histórico |

## 4. Bovinos (`/bovinos`) e Novo bovino (`/bovinos/novo`) — `Bovinos.tsx`

**Filtros:**

- pesquisa "Identificação, marca ou raça";
- Grupo (rebanho, vendidos, mortos, inativos, todos);
- Sexo;
- Situação de alocação;
- Pasto.

Até haver pesquisa ou filtro, a lista fica vazia. Os resultados são paginados.

| Campo | Rótulo | Tipo | Obrig. | Tela | Servidor |
|---|---|---|---|---|---|
| identificacao | Identificação (brinco) | texto | sim | máx. 40 | máx. 40; única na fazenda |
| marca | Marca | texto | sim | máx. 60 | máx. 60 |
| sexo | Sexo | seleção (Fêmea, Macho) | sim | — | Fêmea / Macho |
| raca | Raça | texto | sim | máx. 60 | máx. 60 |
| data_nascimento | Data de nascimento | data | sim | máx. hoje ("A data de nascimento não pode ser futura.") | não futura; ≥ 01/01/1900 |
| peso_kg | Peso (kg) | número | sim | 0,01 a 3000, passo 0,01 | decimal até 3000, 2 casas |

Não existe campo de pasto. O aviso da tela é: "O bovino é cadastrado ativo, vivo e pendente de alocação."

| Comando | Comportamento |
|---|---|
| **Pesquisar** / **Limpar** | Aplica ou limpa os filtros (ficam na URL) |
| **+ Novo bovino** | Abre o formulário (exige `bovinos.cadastrar`) |
| **Salvar** | Cria o bovino e abre a ficha |
| **Ficha** | Abre a ficha do bovino |
| ‹ Anterior / Próxima › | Paginação |

## 5. Ficha do bovino (`/bovinos/:id`) — `FichaBovino.tsx`

**Abas:** Movimentações · Vacinações · Manejo e medicamentos · Ocorrências.

**Edição:** usa os mesmos campos do cadastro, **sem identificação**. Nota exibida: "A identificação só pode ser corrigida por retificação do gerente; o pasto é alterado em Movimentação de pastos."

| Diálogo / campo | Rótulo | Tipo | Obrig. | Regras |
|---|---|---|---|---|
| Venda / Morte: data_baixa | Data | data | sim | máx. hoje; ≥ nascimento |
| Venda / Morte: motivo | Motivo | texto longo | sim | 3 a 300 |
| Retificar: campo | Campo | seleção: "Condição (desfazer venda/morte)", "Identificação" | sim | — |
| Retificar: valor_novo | Valor novo | texto | sim | máx. 40 |
| Retificar: motivo | Motivo | texto longo | sim | mínimo 10 |

| Comando | Permissão | Comportamento |
|---|---|---|
| **Editar** → **Salvar alterações** | `bovinos.editar` | Atualiza marca, sexo, raça, nascimento e peso |
| **Alocar em pasto** | `movimentacoes.registrar` | Abre Movimentação de pastos com o bovino selecionado |
| **Registrar venda** → **Confirmar venda** | `bovinos.venda` | Baixa como VENDIDO (ver fluxo 6 do doc. 06) |
| **Registrar morte** → **Confirmar morte** | `bovinos.morte` | Baixa como MORTO |
| **Inativar cadastro** → **Inativar** | `bovinos.inativar` | Inativa com motivo; tira do pasto; cancela agendamentos |
| **Reativar cadastro** | `bovinos.reativar` | Reativa o cadastro (volta sem pasto) |
| **Retificar** | gerente (`bovinos.retificar`) | Correção excepcional auditada |
| Registrar aplicação / Registrar manejo (nas abas) | `vacinacoes.aplicar` / `manejos.registrar` | Lançamentos individuais pela ficha |
| Voltar para a pesquisa | — | Retorna à lista |

## 6. Pastos (`/pastos`) — `Pastos.tsx`

| Campo | Rótulo | Tipo | Obrig. | Tela | Servidor |
|---|---|---|---|---|---|
| nome | Nome | texto | sim | máx. 60 | máx. 60; único entre os ativos |
| tipo | Tipo | seleção (Próprio, Alugado) | não | — | Próprio / Alugado |
| capacidade | Capacidade (cabeças) | inteiro | sim | ≥ 1 | 1 a 100000; na edição, ≥ ocupação atual |
| area_ha | Área (ha) | decimal | não | ≥ 0, passo 0,01 | até 1.000.000 |
| observacoes | Observações | texto longo | não | máx. 500 | máx. 500 |

| Comando | Comportamento |
|---|---|
| **Salvar** | Cadastra o pasto ("Pasto cadastrado.") |
| **Editar** | Diálogo "Editar pasto X" |
| **Inativar** | Diálogo com motivo; recusado se houver animais |
| **Reativar** | Reativa ("Pasto X reativado.") |
| 🔀 Movimentar bovinos | Atalho para Movimentação de pastos |

A tabela mostra a ocupação, as vagas e uma barra de ocupação.

## 7. Movimentação de pastos (`/movimentacoes`) — `Movimentacoes.tsx`

**Seleção:** `SeletorBovinos`, com:

- pesquisa;
- filtro de situação (pendentes / alocados) e de pasto;
- caixa de seleção por linha e "Selecionar todos desta página";
- etiquetas dos selecionados com ✕;
- "Limpar seleção".

| Campo | Rótulo | Tipo | Obrig. | Tela | Servidor |
|---|---|---|---|---|---|
| pasto_destino_id | Pasto de destino | seleção (mostra "N vaga(s)" ou "lotado") | sim | — | pasto ativo |
| data_movimentacao | Data | data | sim | máx. hoje | não futura; ≥ nascimento |
| motivo | Motivo | texto | sim | máx. 300 | 3 a 300 |

| Comando | Comportamento |
|---|---|
| **Movimentar N bovino(s)** | Operação atômica. Antes de enviar, avisa quantos já estão no destino |
| **Estornar** (histórico) | Diálogo "Estornar movimentação" com motivo |

## 8. Tipos de vacina (`/tipos-vacina`) e Medicamentos (`/medicamentos`) — `Cadastros.tsx`

| Tela | Campo | Rótulo | Tipo | Obrig. | Restrições (tela / servidor) |
|---|---|---|---|---|---|
| Tipos de vacina | nome | Nome | texto | sim | máx. 80; único entre os ativos |
| | sexo_indicado | Sexo indicado | seleção (Fêmea, Macho, Ambos) | não | — |
| | idade_indicada | Idade indicada (texto) | texto | não | máx. 100 |
| | idade_minima_meses | Idade mínima (meses) | inteiro | não | 0 a 600; ≤ idade máxima |
| | idade_maxima_meses | Idade máxima (meses) | inteiro | não | 0 a 600 |
| | intervalo_reforco_dias | Reforço a cada (dias) | inteiro | não | 1 a 3650; proibido em dose única |
| | intervalo_minimo_dias | Intervalo mínimo entre doses (dias) | inteiro | não | 1 a 3650 |
| | dose_unica | Dose única | caixa de seleção | não | — |
| | observacoes | Observações | texto longo | não | máx. 500 |
| Medicamentos | nome | Nome comercial | texto | sim | máx. 80; único entre os ativos |
| | principio_ativo | Princípio ativo | texto | não | máx. 100 |
| | apresentacao | Apresentação | texto | não | máx. 100 |
| | unidade_dose | Unidade da dose | seleção (mL, mg, g, UI, dose, comprimido, outro) | não | — |
| | carencia_carne_dias | Carência carne (dias) | inteiro | não | 0 a 3650 |
| | carencia_leite_dias | Carência leite (dias) | inteiro | não | 0 a 3650 |
| | observacoes | Observações | texto longo | não | máx. 500 |

| Comando | Comportamento |
|---|---|
| **Salvar** ("Cadastrar …") | "Cadastro realizado." |
| **Editar** | "Cadastro atualizado." |
| **Inativar** | Diálogo com motivo; "Cadastro inativado." |
| **Reativar** | "X reativado." |

## 9. Vacinações (`/vacinacoes`) — `Vacinacoes.tsx`

**Abas:**

- **Vacinar / agendar**;
- **Pendentes (agendadas)**;
- **Vacinados (aplicadas)**;
- **Reforços** (vencidos e a vencer em 30 dias).

| Modo | Campo | Rótulo | Tipo | Obrig. | Restrições |
|---|---|---|---|---|---|
| ambos | tipo_vacina_id | Vacina | seleção (mostra o reforço em dias) | sim | vacina ativa |
| Registrar aplicação | data_aplicacao | Data de aplicação | data | sim | máx. hoje |
| | dose | Dose | texto | não | máx. 40 (ex.: "2 mL") |
| | lote_produto | Lote do produto | texto | não | máx. 60 |
| Agendar | data_prevista | Data prevista | data | sim | mín. hoje |
| ambos | observacoes | Observações | texto longo | não | máx. 500 |

**Ajudas exibidas na tela:**

- "Se o bovino tiver agendamento pendente desta vacina, ele é baixado automaticamente. O reforço é calculado pela periodicidade da vacina."
- "Cada bovino só pode ter um agendamento pendente por vacina."

| Comando | Comportamento |
|---|---|
| **Registrar aplicação (N)** / **Agendar (N)** | Lançamento coletivo para os N selecionados |
| **Aplicar** (pendentes) | Diálogo "Aplicar <vacina> em <bovino>": data, dose, lote → **Registrar aplicação** |
| **Cancelar** (pendentes) | Diálogo "Cancelar agendamento" com motivo |
| **Anular** (aplicadas) | Diálogo "Anular aplicação" com motivo |

## 10. Manejo (`/manejo`) — `Manejo.tsx` + `FormManejo.tsx`

| Campo | Rótulo | Tipo | Obrig. | Restrições |
|---|---|---|---|---|
| categoria | Categoria | seleção (Cuidados diários, Lactação, Reprodução, Medicamento, Vermífugo, Outro) | sim | — |
| data_manejo | Data | data | sim | máx. hoje; ≥ nascimento; ≤ data de baixa |
| descricao | Descrição do procedimento | texto longo | sim | máx. 500 |
| medicamento_id | Medicamento / vermífugo (só nas categorias Medicamento/Vermífugo) | seleção | não | medicamento ativo |
| dose | Dose | número | não | ≥ 0, passo 0,001; até 100000 |
| unidade_dose | Unidade | seleção | não* | obrigatória se houver dose ("Informe a unidade da dose") |
| via_aplicacao | Via de aplicação | texto | não | máx. 60 (ex.: subcutânea) |

| Comando | Comportamento |
|---|---|
| **Registrar manejo** | "Manejo registrado." |
| **Anular** | Diálogo "Anular manejo" com motivo; "Manejo anulado." |
| Filtro de categoria ("Todos") | Filtra a lista |

## 11. Histórico (`/historico`) — `Historico.tsx`

Tela só de consulta, sem campos de formulário:

- filtro de texto "Filtrar por bovino, descrição ou responsável";
- filtro "Tipo de evento";
- lista do mais recente para o mais antigo, com paginação local.

## 12. Funcionários (`/funcionarios`, `/novo`, `/:id`) — `Funcionarios.tsx`

| Campo | Rótulo | Tipo | Obrig. | Tela | Servidor |
|---|---|---|---|---|---|
| nome | Nome completo | texto | sim | máx. 100 | máx. 100 |
| funcao | Função | texto | sim | máx. 60 | máx. 60 |
| tipo_vinculo | Tipo de vínculo | seleção (Proprietário, CLT, Diarista, Temporário, Terceirizado, Familiar, Outro) | sim | — | lista fechada |
| data_inicio | Data de início | data | sim | máx. hoje | data válida |
| telefone | Telefone | telefone | não | máx. 20 | 8 a 20 caracteres de `0-9 ( ) + -` e espaço, ≥ 8 dígitos |
| cpf | CPF | texto | não | máx. 14 | dígitos verificadores; único na fazenda |
| observacoes | Observações | texto longo | não | máx. 500 | máx. 500 |
| acesso | Acesso ao sistema | rádio: "Não — apenas cadastro (sem e-mail, sem senha, sem convite)" / "Sim — enviar convite para criar senha" | — | — | — |
| email | E-mail do funcionário (só com acesso) | e-mail | sim (com acesso) | máx. 254 | único |
| permissões | Permissões (só com acesso) | caixas de seleção por módulo, com descrição | — | — | só delegáveis |
| data_encerramento | Data de encerramento (inativação) | data | não | máx. hoje | ≥ data de início |

| Comando | Comportamento |
|---|---|
| **+ Novo funcionário** | Abre o cadastro |
| **Cadastrar funcionário** / **Cadastrar e enviar convite** | Cria o cadastro; com acesso, mostra "Funcionário cadastrado" com o código ou o link do convite (sem SMTP) e o botão **Copiar** |
| **Abrir** | Abre o detalhe |
| **Editar** / **Cancelar** | Edição dos dados ("Cadastro atualizado.") |
| **Conceder acesso** | Diálogo: "Será enviado um convite para o funcionário criar a senha. Ajuste as permissões depois de conceder." (ou "A conta anterior será reativada com a mesma senha.") |
| **Revogar acesso** | Diálogo com motivo: encerra as sessões na hora |
| **Reenviar convite** | Gera um novo código ("Novo convite gerado.") |
| **Salvar permissões** | Envia só as diferenças ("Permissões salvas. O efeito é imediato." / "Nenhuma alteração para salvar.") |
| **Restaurar padrão (só as próprias atividades)** | Marca só as permissões padrão |
| **Inativar** / **Reativar** | Inativação com motivo e data de encerramento ("O acesso ao sistema também é encerrado. O histórico de atividades é preservado.") |

## 13. Atividades (`/atividades`) — `Atividades.tsx`

**Abas:** Pendentes · Concluídas · Canceladas. O funcionário sem `atividades.consultar` vê só "Atividades atribuídas a você."

| Modo | Campo | Rótulo | Tipo | Obrig. | Restrições |
|---|---|---|---|---|---|
| Distribuir | descricao | Descrição | texto | sim | máx. 300 |
| | responsavel_id | Responsável | seleção ("Nome — Função", com "(sem acesso ao sistema)" quando for o caso) | sim | funcionário ativo |
| | prazo | Prazo | data | não | mín. hoje |
| Registrar como realizada | descricao | Descrição | texto | sim | máx. 300 |
| | executado_por | Executada por | seleção | sim | funcionário ativo |
| | data_execucao | Data de execução | data | sim | máx. hoje |
| | observacao_execucao | Observação | texto longo | não | máx. 500 |
| Concluir (diálogo) | executado_por | Executada por | seleção | não | outro executor só com `atividades.cadastrar` |
| | data_execucao | Data de execução | data | sim | máx. hoje |
| | observacao_execucao | Observação | texto longo | não | máx. 500 |

| Comando | Comportamento |
|---|---|
| **Distribuir** | "Atividade distribuída."; o responsável é notificado |
| **Registrar como realizada** | "Atividade registrada como realizada." |
| **Concluir** | Diálogo "Concluir atividade" → "Atividade concluída." |
| **Cancelar** | Diálogo "Cancelar atividade" com motivo → "Atividade cancelada." |

## 14. Notificações (`/notificacoes`) — `Notificacoes.tsx`

**Filtros:**

- Prioridade (com o número de não lidas por prioridade);
- Leitura (todas / lidas / não lidas);
- Situação (abertas / resolvidas / todas).

| Comando | Comportamento |
|---|---|
| **Marcar todas como lidas** | Marca as visíveis (respeitando o filtro de prioridade) |
| **Marcar como lida** | Marca uma notificação |
| **Abrir** | Vai à tela relacionada e marca como lida |

## 15. Configurações (`/configuracoes`) — `Configuracoes.tsx`

| Campo | Rótulo | Tipo | Obrig. | Restrições |
|---|---|---|---|---|
| senha_atual | Senha atual | senha | sim | deve conferir |
| nova_senha | Nova senha | senha | sim | 8 a 128 |
| confirmacao | Confirme a nova senha | senha | sim | igual à nova senha |
| nome | Nome da fazenda (só gerente) | texto | sim | máx. 100 |

| Comando | Comportamento |
|---|---|
| **Alterar senha** | "Senha alterada. As outras sessões abertas foram encerradas." |
| **Salvar nome** | "Dados da propriedade atualizados." |

Blocos de consulta da tela:

- "Minha conta";
- "Minhas permissões" (com a descrição de cada permissão);
- "Convites de acesso" (gerente).
