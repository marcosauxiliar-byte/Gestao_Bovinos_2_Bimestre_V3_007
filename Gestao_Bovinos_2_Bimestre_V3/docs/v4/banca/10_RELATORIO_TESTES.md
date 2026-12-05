# 10 — Relatório de testes

Execução final da Etapa 3 em **03/12/2026**, nesta máquina de desenvolvimento:

- Windows 11, Python 3.15.2, SQLite 3.53.4, Node 22.23.1, Microsoft Edge (headless);
- todos os resultados abaixo são das execuções reais desse dia;
- as saídas completas estão em `frontend/e2e/evidencias/2026-12-03_validacao_final/`.

**Banco de dados:** todos os testes usam banco **temporário** de testes, criado e descartado a cada execução. O banco de produção (`dados_v4.sqlite3`) e o backup da V3 não foram abertos.

## 1. Resumo

| Verificação | Comando | Resultado esperado | Resultado obtido |
|---|---|---|---|
| Testes automatizados do backend | `python -m unittest discover -s backend/v4/testes` | 108 testes sem falha | **108 testes, OK** (94,8 s; execução após os ajustes finais) |
| Verificação de tipos do frontend | `npx tsc -b` (em `frontend/`) | sem erros | **sem erros** (código de saída 0) |
| Lint do frontend | `npm run lint` (oxlint 1.81.0) | sem erros e sem avisos | **0 erros, 0 avisos** (código de saída 0) |
| Build de produção | `npm run build` | build gerado | **build gerado** em `frontend/dist` (45 módulos; JS principal 196,66 kB, 61,72 kB gzip) |
| Testes E2E no navegador | `npm run e2e` | 52 passos aprovados, sem erro de JavaScript | **52/52 aprovados**; 0 exceções JS |
| Erros no console do navegador | (coletado pelo E2E) | só respostas de erro provocadas pelos testes negativos | **6 registros, todos esperados** (ver seção 3.2) |
| Validação da implantação (simulação, sem Docker) | `python scripts/validar_implantacao.py` | 15 verificações | **15/15 aprovadas** |
| Build e execução do contêiner Docker | `docker build` / `docker compose up` | imagem e contêiner saudáveis | **NÃO EXECUTADO**: Docker não está instalado nesta máquina (`docker`: comando não reconhecido; WSL ausente) |

## 1.1 Execução de 04/12/2026 (documento 007)

Os 108 testes automatizados do backend foram executados de novo, com 108 aprovados, e os 19 casos de teste funcionais do capítulo 7 do documento 007 (CT-01 a CT-19) foram executados na interface, com 19 aprovados. Detalhes, cenários e mensagens obtidas: [../../007/CASOS_DE_TESTE_007.md](../../007/CASOS_DE_TESTE_007.md).

## 2. Testes automatizados do backend (108)

| Arquivo | Testes | Escopo |
|---|---|---|
| `test_regras_v4.py` | 33 | Regras no banco e nos serviços: cadastro sem pasto, movimentações, proibição de exclusão, condição do animal, vacinações/manejos/atividades, funcionários, usuários |
| `test_api_v4.py` | 40 | API HTTP real (servidor iniciado em porta livre): cadastro, movimentação, ativação, exclusão proibida, permissões, isolamento, vacinação, baixa e retificação, histórico/auditoria, campos não permitidos, segurança HTTP, concorrência, convites e painel |
| `test_etapa3.py` | 15 | Funcionários sem acesso, concessão/revogação de acesso, **permissões individuais (padrão = só `atividades.concluir` e `notificacoes.consultar`)**, notificações por permissão, isolamento, **mensagens de nome duplicado de vacina/medicamento** |
| `test_migracao_v3_v4.py` | 13 | Migração V3 → V4 em cópia temporária: origem intacta, relatórios, nenhuma linha descartada, inconsistências, relacionamentos, estados, isolamento, **permissões dos funcionários migrados (concessões explícitas, efetivas e revogáveis)** |
| `test_compat_v3.py` | 7 | Contrato da API V3 sobre o backend V4 e adaptador |
| **Total** | **108** | Resultado: `Ran 108 tests in 94.813s ... OK` |

A lista completa (nome de cada teste) está no Anexo A.

### 2.1 Ajustes finais de 03/12/2026 (antes da Etapa 4)

| Ajuste | Teste criado | Cenário e resultado esperado | Resultado obtido |
|---|---|---|---|
| Mensagem corrigida para "Já existe uma vacina **ativa** com este nome" (`servicos/sanidade.py`) | `TestMensagensCadastrosSanitarios.test_nome_duplicado_de_vacina_e_medicamento` | Vacina duplicada no cadastro, na edição e na reativação, e medicamento duplicado, devolvem 409 com o texto exato e a concordância correta | Aprovado |
| Permissões dos funcionários migrados da V3 | `TestPermissoesMigradas.test_funcionario_migrado_recebe_as_consultas_da_v3_como_concessoes_explicitas` | O funcionário migrado tem exatamente as 8 consultas da V3 em `funcionario_permissoes` (concedida = 1), sem nenhuma escrita; gerentes sem concessões; padrão do perfil inalterado | Aprovado |
| | `TestPermissoesMigradas.test_permissoes_migradas_sao_efetivas_e_revogaveis_pelo_gerente` | Na sessão do funcionário: as permissões efetivas são as consultas da V3 + o padrão; consulta 200 e escrita 403. O gerente revoga `bovinos.consultar` e o efeito é imediato na sessão aberta (403) | Aprovado |

Evidência: `frontend/e2e/evidencias/2026-12-03_ajustes_finais/resultado_backend.txt`. O E2E não precisou ser repetido: os ajustes não alteram o frontend, e a mensagem corrigida só aparece no cenário de nome duplicado, que o roteiro não percorre.

## 3. Testes E2E no navegador (52 passos)

**Ferramenta:** `frontend/e2e/`, sem dependências externas.

- **Navegador:** Edge real em modo *headless*, controlado pelo Chrome DevTools Protocol.
- **Servidor:** o backend V4 sobe com banco temporário e serve o build de produção.
- **Dados de teste:** e-mails únicos por execução e senha descartável gerada a cada rodada.
- **Configuração de teste:** `GB_NOTIFICACOES_INTERVALO=0`, para que as pendências sejam recalculadas a cada consulta. Em produção o recálculo é a cada 15 s.

### 3.1 Cenários, resultado esperado e obtido

Cada passo só é aprovado quando o resultado esperado descrito no seu nome é verificado na tela, pelo texto, pelo estado ou pela URL, e quando necessário também pela API.

| # | Cenário (resultado esperado) | Resultado | Observação |
|---|---|---|---|
| 1 | Tela inicial abre no login (pt-BR, sem tela branca) | Aprovado |  |
| 2 | Cadastro do proprietário: senha de confirmação divergente é recusada no formulário | Aprovado |  |
| 3 | Cadastro do proprietário e entrada automática no painel | Aprovado |  |
| 4 | Painel com banco vazio mostra zeros reais (sem dados fictícios) | Aprovado |  |
| 5 | Menu do gerente mostra todos os módulos | Aprovado |  |
| 6 | Logout e login do gerente | Aprovado |  |
| 7 | Login com senha errada mostra mensagem de erro | Aprovado | resposta de erro **esperada** (teste negativo): 401 POST http://127.0.0.1:8077/api/v4/auth/login |
| 8 | Cadastro de pastos (Piquete 1 cap. 2; Piquete 2 cap. 10) | Aprovado |  |
| 9 | Validação: capacidade zero é bloqueada no formulário | Aprovado |  |
| 10 | Novo bovino: sem campo de pasto, nascimento limitado a hoje, peso decimal | Aprovado |  |
| 11 | Cadastro do bovino BR-001 → ativo, vivo e pendente de alocação | Aprovado |  |
| 12 | Cadastro do bovino BR-002 → ativo, vivo e pendente de alocação | Aprovado |  |
| 13 | Cadastro do bovino BR-003 → ativo, vivo e pendente de alocação | Aprovado |  |
| 14 | Identificação duplicada é recusada com mensagem | Aprovado | resposta de erro **esperada** (teste negativo): 409 POST http://127.0.0.1:8077/api/v4/bovinos |
| 15 | Pesquisa de bovinos paginada só após pesquisar | Aprovado |  |
| 16 | Primeira alocação individual a partir da ficha (Movimentação de pastos) | Aprovado |  |
| 17 | Movimentação coletiva: capacidade insuficiente bloqueia o envio | Aprovado |  |
| 18 | Movimentação coletiva atômica para Piquete 2 | Aprovado |  |
| 19 | Transferência individual (BR-002: Piquete 2 → Piquete 1) e estorno | Aprovado |  |
| 20 | Tipo de vacina com reforço | Aprovado |  |
| 21 | Inativação e reativação de tipo de vacina (com motivo) | Aprovado |  |
| 22 | Vacinação individual (aplicação direta em BR-001) | Aprovado |  |
| 23 | Vacinação coletiva agendada (3 bovinos, Brucelose) | Aprovado |  |
| 24 | Pendentes x vacinados separados; aplicação de agendamento | Aprovado |  |
| 25 | Cadastro de medicamento | Aprovado |  |
| 26 | Manejo de vermifugação com medicamento em BR-002 | Aprovado |  |
| 27 | Ficha de BR-002 com histórico individual completo | Aprovado |  |
| 28 | Edição do bovino (peso decimal) sem alterar pasto | Aprovado |  |
| 29 | Venda de BR-003 (sai do pasto; termo "Vendido") | Aprovado |  |
| 30 | Funcionário SEM acesso (sem e-mail, sem convite) | Aprovado |  |
| 31 | CPF inválido é recusado com mensagem | Aprovado | resposta de erro **esperada** (teste negativo): 400 POST http://127.0.0.1:8077/api/v4/funcionarios |
| 32 | Funcionário COM acesso: permissões individuais e convite (código manual sem SMTP) | Aprovado |  |
| 33 | Painel de equipe: convite pendente aparece na lista | Aprovado |  |
| 34 | Atividade para funcionário sem acesso e conclusão registrada pelo gerente | Aprovado |  |
| 35 | Lançamento de atividade já realizada; data futura bloqueada | Aprovado |  |
| 36 | Atividade atribuída à Maria (antes do aceite do convite não é possível: só funcionários ativos) | Aprovado |  |
| 37 | Central de notificações do gerente (dados reais, prioridades, marcar todas) | Aprovado |  |
| 38 | Aceite do convite pela funcionária (link com código) e entrada | Aprovado |  |
| 39 | Menu da funcionária mostra só o autorizado | Aprovado |  |
| 40 | Acesso direto a rotas não autorizadas mostra "Acesso não autorizado" | Aprovado |  |
| 41 | Backend recusa (403) operação não concedida mesmo chamada diretamente | Aprovado | resposta de erro **esperada** (teste negativo): 403 POST http://127.0.0.1:8077/api/v4/pastos |
| 42 | Funcionária vê a própria atividade e a notificação de atribuição; conclui | Aprovado |  |
| 43 | Funcionária movimenta bovino (permissão concedida) mas não vê botões de venda/morte | Aprovado |  |
| 44 | Gerente revoga o acesso: sessão da funcionária é encerrada, cadastro segue ativo | Aprovado | resposta de erro **esperada** (teste negativo): 401 GET http://127.0.0.1:8077/api/v4/auth/sessao |
| 45 | Permissões de João (sem acesso) não aparecem; gerente pode conceder acesso depois | Aprovado |  |
| 46 | Inativação de pasto com animais é recusada; pasto vazio pode ser inativado e reativado | Aprovado | resposta de erro **esperada** (teste negativo): 409 POST http://127.0.0.1:8077/api/v4/pastos/0c1d936493eb47628531e8d155c8f739/inativar |
| 47 | Painel reflete dados reais e cards levam ao filtro | Aprovado |  |
| 48 | Persistência: recarregar a página mantém sessão e dados | Aprovado |  |
| 49 | Responsividade celular (390px): sem rolagem horizontal; menu recolhível | Aprovado |  |
| 50 | Responsividade tablet (820px): sem rolagem horizontal; menu recolhível | Aprovado |  |
| 51 | Morte de BR-002 e inativação/reativação de cadastro com motivo | Aprovado |  |
| 52 | Isolamento: outra propriedade não vê nada da primeira | Aprovado |  |

**Resultado obtido:** 52/52 passos aprovados.

### 3.2 Console do navegador

- **Exceções de JavaScript:** nenhuma.
- **Telas brancas:** nenhuma.
- **Avisos de React:** nenhum.

Os 6 registros do console são do tipo "Failed to load resource". O navegador os grava sozinho quando o servidor responde com erro, e cada um corresponde a um teste negativo proposital:

| Resposta | Teste negativo |
|---|---|
| 401 `POST /api/v4/auth/login` | Login com senha errada |
| 409 `POST /api/v4/bovinos` | Identificação duplicada |
| 400 `POST /api/v4/funcionarios` | CPF inválido |
| 403 `POST /api/v4/pastos` | Funcionária sem permissão tentando cadastrar pasto pela API |
| 401 `GET /api/v4/auth/sessao` | Sessão da funcionária após a revogação do acesso |
| 409 `POST /api/v4/pastos/{id}/inativar` | Inativar pasto com animais |

### 3.3 Histórico das execuções E2E

| Data | Resultado | Situação |
|---|---|---|
| 02/12/2026 | 27/52 → 46/52 → 51/52 → **52/52** | Ciclo de correção. Defeitos reais corrigidos: rota da conta anterior reaproveitada após o logout; rótulo de carregamento dos medicamentos; resumo da seleção de bovinos. Os demais ajustes foram de sincronização do roteiro |
| 02/12/2026 (noite) | 50/52 | Execução interrompida pelo desligamento. As 2 falhas (notificação de convite pendente e notificação de atividade da funcionária) ocorreram porque o novo executor `executar.mjs` não definia `GB_NOTIFICACOES_INTERVALO=0`: as pendências só são recalculadas a cada 15 s. Era configuração do teste, não defeito; corrigido no executor |
| 03/12/2026 | **52/52** | Execução final (esta) |

### 3.4 Evidências (capturas de tela)

Estão em `frontend/e2e/evidencias/2026-12-03_validacao_final/` (e `2026-12-02_validacao_etapa3/`):

- `01-painel-vazio.png`: painel com zeros reais;
- `02-ficha-bovino.png`: ficha com histórico;
- `03-notificacoes.png`: central de notificações;
- `04-painel-dados.png`: painel com dados reais;
- `05-celular.png` / `05-tablet.png` e `06-celular-menu.png` / `06-tablet-menu.png`: responsividade a 390 px e 820 px.

## 4. Validação da implantação (simulação da imagem Docker)

Sem Docker, `scripts/validar_implantacao.py` reproduz em pasta temporária:

- a montagem de arquivos da imagem (`backend/v4` sem testes + `frontend/dist`);
- as variáveis do `Dockerfile` (`HOST=0.0.0.0`, `PORT`, `GB_DB_PATH` em um "volume", `GB_FRONTEND_DIST`);
- o **mesmo comando do HEALTHCHECK**.

O processo é encerrado e recriado sobre o mesmo volume para testar a persistência. O backup é feito com a API de backup on-line do SQLite e restaurado em outro volume.

| # | Verificação | Resultado | Detalhe |
|---|---|---|---|
| 1 | Montagem da imagem: testes excluídos, frontend compilado incluído | Aprovado |  |
| 2 | HEALTHCHECK do Dockerfile retorna sucesso | Aprovado |  |
| 3 | GET /api/v4/saude | Aprovado | {"status": "ok", "versao": "4.0.0-etapa3"} |
| 4 | Frontend servido na raiz (index.html) | Aprovado |  |
| 5 | Rota da SPA (/bovinos/{id}) devolve index.html | Aprovado |  |
| 6 | Rota da SPA (/funcionarios) devolve index.html | Aprovado |  |
| 7 | API desconhecida responde 404 em JSON (não cai na SPA) | Aprovado |  |
| 8 | DELETE recusado (405: sem exclusão definitiva) | Aprovado |  |
| 9 | Cadastro do proprietário pela API | Aprovado | HTTP 201 |
| 10 | Login | Aprovado |  |
| 11 | Cadastro de pasto | Aprovado |  |
| 12 | Cadastro de bovino | Aprovado |  |
| 13 | Persistência após recriar o processo sobre o mesmo volume | Aprovado | antes={'bovinos': 1, 'pastos': 1} depois={'bovinos': 1, 'pastos': 1} |
| 14 | Backup on-line íntegro (integrity_check) | Aprovado | integrity=ok bovinos=1 |
| 15 | Restauração em volume novo: login e dados conferem | Aprovado | restaurado={'bovinos': 1, 'pastos': 1} |

**Resultado obtido:** 15/15. **Isto não substitui o teste em Docker.** Não foram validados a imagem base, o build multi-stage, o usuário sem privilégios, o volume nomeado e o `read_only` do Compose.

## 5. Limitações dos testes

1. **Docker não testado:** o Docker não está instalado (nem o WSL). `Dockerfile` e `docker-compose.yml` foram revisados, mas **não construídos nem executados**. A simulação da seção 4 cobre o comportamento da aplicação, não o contêiner.
2. **SMTP real não testado:** os testes usam um enviador em memória (backend) ou ficam sem SMTP, com o convite exibido ao gerente (E2E). Não houve envio real de e-mail.
3. **Navegadores:** só o Microsoft Edge (Chromium) foi testado. Firefox e Safari não foram testados.
4. **Dispositivos:** a responsividade foi verificada por emulação de largura (390 px e 820 px) no Edge, não em aparelhos físicos.
5. **Carga e desempenho:** não houve teste de carga. Há um teste de concorrência de escrita (`TestConcorrenciaEArquivos`), e o SQLite com um único processo atende uso de pequena e média escala.
6. **HTTPS:** não testado. Depende do proxy reverso da hospedagem (Etapa 4).
7. **Migração V3 → V4:** testada apenas em cópias temporárias. **A migração definitiva não foi executada** (aguarda autorização).

## Anexo A — Lista dos 108 testes do backend

### test_api_v4.py — Testes de integração da API V4 (servidor HTTP real + banco SQLite temporário).

**TestCadastroBovino** (4) 

- `test_cadastro_sem_pasto_fica_ativo_vivo_e_pendente`
- `test_cadastro_informando_pasto_e_recusado`
- `test_validacoes_do_cadastro`
- `test_edicao_nao_altera_pasto_nem_identificacao`

**TestMovimentacao** (6) 

- `test_primeira_alocacao_registra_origem_destino_data_motivo_responsavel`
- `test_transferencia_individual_e_coletiva`
- `test_capacidade_maxima`
- `test_rollback_da_movimentacao_coletiva`
- `test_estorno_da_ultima_movimentacao`
- `test_movimentacao_exige_motivo_e_data_valida`

**TestAtivacaoInativacao** (4) 

- `test_bovino_inativar_libera_pasto_e_reativar_volta_pendente`
- `test_pasto_ocupado_nao_inativa_e_inativo_nao_recebe`
- `test_tipo_de_vacina_e_medicamento`
- `test_fazenda_inativa_bloqueia_operacoes_e_funcionarios`

**TestExclusaoProibida** (1) 

- `test_delete_recusado_na_api_e_no_banco`

**TestPermissoes** (2) 

- `test_funcionario_sem_permissao`
- `test_funcionario_inativo_perde_acesso`

**TestIsolamento** (1) 

- `test_fazendas_nao_enxergam_nem_alteram_dados_umas_das_outras`

**TestVacinacao** (7) 

- `test_vacinacao_direta_sem_agendamento`
- `test_vacinacao_agendada`
- `test_aplicacao_direta_cumpre_agendamento_pendente`
- `test_reforco_intervalo_dose_unica_e_duplicidade`
- `test_criterios_de_sexo_e_idade`
- `test_lote_de_vacinacao_e_atomico`
- `test_cancelar_anular_e_retificar`

**TestBaixaERetificacao** (3) 

- `test_venda_libera_pasto_e_cancela_agendamentos`
- `test_morte_com_data_invalida`
- `test_retificacao_autorizada_pelo_gerente`

**TestHistoricoEAuditoria** (2) 

- `test_historico_preservado_e_imutavel`
- `test_manejo_anulado_permanece_registrado`

**TestCamposNaoPermitidos** (1) 

- `test_campos_arbitrarios_sao_recusados`

**TestSegurancaHTTP** (5) 

- `test_limite_de_tentativas_de_login`
- `test_logout_revoga_sessao`
- `test_troca_de_senha_revoga_outras_sessoes`
- `test_tamanho_formato_e_erros_sem_detalhes_internos`
- `test_senhas_e_tokens_nao_sao_gravados_em_claro`

**TestConcorrenciaEArquivos** (2) 

- `test_movimentacoes_simultaneas_nao_excedem_capacidade`
- `test_json_aninhado_e_rotas_do_frontend`

**TestConvitesEPainel** (2) 

- `test_convite_uso_unico_e_falha_de_envio`
- `test_indicadores_do_painel_com_dados_reais`

### test_compat_v3.py — Regressão: a API da V3 (usada pelo frontend atual) continua funcionando no backend V4.

**TestContratoV3xV4** (1) 

- `test_mesmo_roteiro_mesmo_estado`

**TestMigracaoParaBackendV4** (1) 

- `test_banco_v3_migrado_abre_no_backend_v4`

**TestAdaptadorV3** (5) 

- `test_campos_arbitrarios_e_pasto_no_cadastro_sao_recusados`
- `test_ficha_nao_altera_pasto_e_venda_nao_volta_sem_retificacao`
- `test_vacina_duplicada_e_movimento_lotado`
- `test_convite_funcionario_tarefas_e_permissoes`
- `test_estado_reflete_inativacoes`

### test_etapa3.py — Testes de integração da Etapa 3 (servidor HTTP real + banco temporário vazio).

**TestFuncionariosSemAcesso** (3) 

- `test_cadastro_sem_email_sem_credenciais_e_sem_convite`
- `test_atividade_atribuida_e_executada_por_funcionario_sem_acesso`
- `test_inativar_funcionario_exige_motivo_e_bloqueia_novas_atividades`

**TestAcessoAoSistema** (4) 

- `test_funcionario_com_acesso_convite_permissoes_e_vinculo`
- `test_concessao_posterior_e_revogacao_sem_inativar`
- `test_revogar_antes_do_aceite_cancela_convite`
- `test_sem_smtp_o_codigo_e_entregue_ao_gerente`

**TestPermissoesIndividuais** (1) 

- `test_menor_privilegio_e_validacao_em_acesso_direto`

**TestNotificacoes** (4) 

- `test_pendencias_reais_prioridades_leitura_e_resolucao`
- `test_sem_alertas_para_bovinos_mortos_vendidos_ou_inativos`
- `test_eventos_atividades_atrasadas_permissoes_e_isolamento`
- `test_movimentacao_concluida_notifica_quem_consulta_movimentacoes`

**TestIsolamentoEtapa3** (2) 

- `test_funcionarios_de_outra_fazenda_inacessiveis`
- `test_paginacao_e_filtros_de_bovinos`

**TestMensagensCadastrosSanitarios** (1) Mensagens de nome duplicado com a concordância correta (vacina: feminino; medicamento: masculino).

- `test_nome_duplicado_de_vacina_e_medicamento`

### test_migracao_v3_v4.py — Testes da migração V3 -> V4 com um banco V3 sintético cheio de inconsistências.

**TestMigracao** (11) 

- `test_origem_intacta_e_relatorios_gerados`
- `test_nenhuma_linha_descartada`
- `test_inconsistencias_identificadas`
- `test_relacionamentos_por_id`
- `test_bovino_em_pasto_inexistente_fica_pendente`
- `test_estados_separados`
- `test_isolamento_mesmo_id_em_fazendas_diferentes`
- `test_regras_ativas_apos_migracao`
- `test_senha_v3_continua_valida`
- `test_destino_existente_nao_e_sobrescrito`
- `test_falha_nao_deixa_destino`

**TestPermissoesMigradas** (2) Etapa 3: nenhuma consulta é automática para funcionários. Quem já usava a V3 mantém as consultas que

- `test_funcionario_migrado_recebe_as_consultas_da_v3_como_concessoes_explicitas`
- `test_permissoes_migradas_sao_efetivas_e_revogaveis_pelo_gerente`

### test_regras_v4.py — Testes das regras de integridade do schema V4 (banco em memória).

**TestRegra1CadastroSemPasto** (6) 

- `test_cadastro_com_pasto_e_recusado`
- `test_novo_bovino_fica_ativo_vivo_e_pendente`
- `test_cadastro_inicial_nao_pode_ser_baixa_ou_inativo`
- `test_nascimento_futuro_recusado`
- `test_edicao_nao_altera_pasto`
- `test_identificacao_unica_por_fazenda_mas_livre_entre_fazendas`

**TestMovimentacoes** (7) 

- `test_primeira_alocacao_e_transferencia_registradas`
- `test_capacidade_em_lote_e_atomica`
- `test_origem_deve_ser_posicao_atual`
- `test_pasto_inativo_nao_recebe_e_ocupado_nao_inativa`
- `test_capacidade_nao_reduz_abaixo_da_ocupacao`
- `test_estorno_apenas_da_ultima_e_volta_a_origem`
- `test_isolamento_entre_fazendas`

**TestProibicaoDeExclusao** (5) 

- `test_delete_bloqueado_em_todos_os_cadastros_e_eventos`
- `test_inativacao_exige_motivo_e_e_auditada`
- `test_registros_de_fonte_migracao_nao_podem_ser_criados_pela_aplicacao`
- `test_cancelamento_sem_motivo_e_recusado_mesmo_com_data`
- `test_historico_e_auditoria_imutaveis`

**TestCondicaoDoAnimal** (3) 

- `test_animal_alocado_precisa_sair_do_pasto_antes_da_baixa`
- `test_morto_nao_volta_sem_retificacao_de_gerente`
- `test_inativacao_cadastral_independe_da_condicao`

**TestVacinacoesManejosAtividades** (5) 

- `test_um_pendente_por_animal_e_vacina`
- `test_ciclo_aplicar_anular_retificar`
- `test_cancelamento_exige_motivo_e_tipo_inativo_bloqueia`
- `test_manejo_so_pode_ser_anulado`
- `test_atividade_concluida_e_final`

**TestFuncionariosEtapa3** (5) 

- `test_funcionario_sem_acesso_nao_exige_email_e_executa_atividade`
- `test_acesso_exige_email_e_revogacao_inativa_conta_e_sessoes`
- `test_permissao_exclusiva_e_gerente_recusados_e_cpf_valido`
- `test_atividade_para_funcionario_inativo_recusada`
- `test_notificacao_aberta_unica_por_chave`

**TestUsuarios** (2) 

- `test_ultimo_gerente_nao_pode_ser_inativado`
- `test_inativar_funcionario_revoga_sessoes`
