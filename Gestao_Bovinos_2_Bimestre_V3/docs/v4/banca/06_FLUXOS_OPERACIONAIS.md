# 06 — Fluxos operacionais

Cada fluxo indica a tela, os comandos reais, a chamada à API e o efeito no banco. Todos foram percorridos no navegador pelo roteiro E2E (`frontend/e2e/roteiro.mjs`); o resultado está em `10_RELATORIO_TESTES.md`.

## 1. Cadastro de bovino sem pasto

```
Bovinos ─► "+ Novo bovino" ─► formulário (sem campo de pasto) ─► "Salvar"
   POST /api/v4/bovinos  {identificacao, marca, sexo, raca, data_nascimento, peso_kg}
   ├─ 201: bovino ativo=1, condicao=VIVO, pasto_id=NULL  → situação "Pendente de alocação"
   │       historico: "cadastro" · notificação ALOCACAO_PENDENTE (MÉDIA, para bovinos.consultar)
   │       tela: ficha do bovino com "Bovino cadastrado com sucesso. Ele está pendente de alocação."
   ├─ 409: "Identificação já cadastrada nesta propriedade"
   └─ 400: data de nascimento futura / campo obrigatório / pasto_id enviado ("Campo não permitido")
```

**Barreiras da regra "sem pasto no cadastro":**

1. O formulário não tem o campo.
2. O `Esquema` do serviço recusa `pasto_id`.
3. O trigger do banco recusa a inserção com pasto ("Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial").
4. A edição também não altera o pasto ("O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos").

## 2. Alocação inicial e transferência

```
Ficha do bovino (pendente) ─► "Alocar em pasto" ─► Movimentação de pastos (bovino já selecionado)
ou Movimentação de pastos ─► pesquisar ─► marcar 1..N bovinos ─► pasto de destino (mostra vagas) ─► data ─► motivo
   ─► "Movimentar N bovino(s)"
   POST /api/v4/movimentacoes {bovino_ids[], pasto_destino_id, data_movimentacao, motivo}
   ├─ valida TODOS antes de gravar: ativo e vivo · não está no destino · data ≥ nascimento · vagas ≥ quantidade
   ├─ 201: 1 linha em movimentacoes por animal
   │        tipo = ALOCACAO (sem pasto) ou TRANSFERENCIA (com pasto) · lote_id comum se coletiva
   │        bovinos.pasto_id atualizado por trigger · notificação MOVIMENTACAO_CONCLUIDA
   │        tela: "N bovino(s) movimentado(s) para <pasto>."
   └─ 409: "Capacidade insuficiente no pasto X: N vaga(s) para M animal(is). Nenhum animal foi movimentado."
```

**Estorno:**

- Comando: Histórico de movimentações → "Estornar" → motivo → `POST /api/v4/movimentacoes/{id}/estornar`.
- Só a última movimentação do animal pode ser estornada.
- O estorno cria uma movimentação `ESTORNO` que devolve o animal à posição anterior, inclusive "pendente de alocação".

## 3. Vacinação individual e coletiva

**Pré-requisito:** tipo de vacina ativo, cadastrado em "Tipos de vacina" (nome, sexo indicado, idades mínima e máxima, reforço, intervalo mínimo, dose única).

```
Vacinações ─► aba "Vacinar / agendar"
   modo "Registrar aplicação": selecionar 1..N bovinos ─► vacina ─► data de aplicação (≤ hoje) ─► dose/lote/obs
       POST /api/v4/vacinacoes/aplicacoes {bovino_ids[], tipo_vacina_id, data_aplicacao, dose, lote_produto, observacoes}
       ├─ valida para cada animal: ativo e vivo · sexo indicado · idade mín./máx. na data · dose única · intervalo
       │   mínimo · não duplicada na mesma data
       ├─ agendamento PENDENTE da mesma vacina é baixado (vira APLICADA)
       └─ 201: "N aplicação(ões) registrada(s)."
   modo "Agendar": selecionar 1..N ─► vacina ─► data prevista (≥ hoje)
       POST /api/v4/vacinacoes/agendamentos → "N agendamento(s) criado(s)."
       └─ 409: "Bovino X já possui agendamento pendente de <vacina>"
Abas: "Pendentes (agendadas)" ─► "Aplicar" / "Cancelar"   ·   "Vacinados (aplicadas)" ─► "Anular"
      "Reforços" (vencidos e a vencer em 30 dias; exige painel.consultar)
Ficha do bovino ─► aba "Vacinações": aplicação individual a partir da ficha
```

**Notificações de vacinação** (para `vacinacoes.consultar`):

- vacinação atrasada (ALTA);
- vacinação prevista nos próximos dias (MÉDIA);
- reforço vencido (ALTA);
- reforço nos próximos 7 dias (MÉDIA).

## 4. Cadastro de funcionário com e sem acesso

```
Funcionários ─► "+ Novo funcionário"
   Dados: nome, função, tipo de vínculo, telefone, CPF, data de início, observações
   "Acesso ao sistema":
     (•) Não — apenas cadastro (sem e-mail, sem senha, sem convite) ─► "Cadastrar funcionário"
           POST /api/v4/funcionarios {..., sem email}  → funcionário ativo, acesso_sistema=0
     (•) Sim — enviar convite para criar senha ─► e-mail + quadro de permissões ─► "Cadastrar e enviar convite"
           POST /api/v4/funcionarios {..., email, acesso_sistema:true, permissoes:{codigo:true|false}}
           ├─ SMTP configurado: e-mail com código e link (validade 48 h)
           └─ sem SMTP: tela "Funcionário cadastrado" mostra código e link /?convite=CÓDIGO ("Copiar")
Convidado ─► abre o link ─► "Recebi um convite de funcionário" ─► nome, e-mail, senha ─► conta criada e vinculada
   POST /api/v4/auth/convites/aceitar  (código inválido/expirado: "Convite inválido ou expirado")
```

O funcionário sem acesso aparece nas listas de responsável e de executor das atividades, com a marcação "(sem acesso ao sistema)". O gerente registra a conclusão em nome dele.

## 5. Concessão e revogação de permissões

```
Funcionários ─► "Abrir" ─► "Permissões individuais"
   quadro por módulo com descrição; padrão de funcionário = só atividades.concluir e notificacoes.consultar
   marcar/desmarcar ─► "Salvar permissões"
      PUT /api/v4/funcionarios/{id}/permissoes {permissoes: {codigo: true|false}}  (somente as diferenças)
      ├─ grava funcionario_permissoes (concedida 1/0, atualizado_por)
      ├─ efeito imediato (próxima requisição) · notificação "Suas permissões foram alteradas" ao funcionário
      └─ 409: "A permissão X é exclusiva do gerente" (equipe/fazenda/auditoria/retificação)
   "Restaurar padrão (só as próprias atividades)" volta ao padrão do perfil
Conceder acesso (funcionário sem conta) ─► "Conceder acesso" ─► e-mail ─► convite
Revogar acesso ─► "Revogar acesso" ─► motivo
   POST /api/v4/funcionarios/{id}/acesso/revogar
   ├─ conta inativada · sessões encerradas na hora (próxima chamada do funcionário: 401 → tela de login)
   └─ cadastro de funcionário continua ativo; histórico preservado
Inativar funcionário ─► motivo e data de encerramento → também encerra o acesso
```

## 6. Registro de venda e morte

```
Ficha do bovino ─► "Registrar venda" (exige bovinos.venda) ou "Registrar morte" (exige bovinos.morte)
   diálogo: data + motivo ─► "Confirmar venda" / "Confirmar morte"
   POST /api/v4/bovinos/{id}/baixa {condicao: VENDIDO|MORTO, data_baixa, motivo}
   Em uma transação:
     1. movimentação SAIDA do pasto atual (libera a vaga)
     2. agendamentos PENDENTES de vacina → CANCELADA ("Cancelado automaticamente: registro de venda|morte")
     3. condicao = VENDIDO|MORTO, data_baixa, motivo_baixa
     4. notificação BOVINO_VENDA (INFORMATIVA) ou BOVINO_MORTE (ALTA) para bovinos.consultar
   tela: "Venda registrada." / "Morte registrada."; termos "Vendido"/"Morto" na ficha e nas listas
Desfazer: somente o gerente, por "Retificar" (campo "Condição (desfazer venda/morte)", motivo ≥ 10 caracteres)
   POST /api/v4/bovinos/{id}/retificacoes → registro em retificacoes + auditoria
```

Quem não tem as permissões **não vê** os botões. Se a chamada for feita direto à API, a resposta é 403.

## 7. Notificações

```
Origem                                   Tipo                      Prioridade   Quem recebe
Cálculo periódico das pendências (a cada 15 s, por fazenda, ao consultar):
  vacinação prevista vencida             VACINACAO_ATRASADA        ALTA         vacinacoes.consultar
  vacinação prevista próxima             VACINACAO_PROXIMA         MÉDIA        vacinacoes.consultar
  reforço vencido / próximos 7 dias      VACINACAO_ATRASADA/PROX.  ALTA/MÉDIA   vacinacoes.consultar
  bovinos sem pasto                      ALOCACAO_PENDENTE         MÉDIA        bovinos.consultar
  pasto lotado / quase lotado            PASTO_LOTADO/QUASE_LOTADO ALTA/MÉDIA   pastos.consultar
  atividade atrasada / vencendo          ATIVIDADE_ATRASADA/VENC.  ALTA/MÉDIA   atividades.consultar
  convite expirado / pendente            CONVITE_EXPIRADO/PENDENTE MÉDIA/INFO.  equipe.gerenciar
Eventos (no momento da operação):
  venda / morte                          BOVINO_VENDA/BOVINO_MORTE INFO./ALTA   bovinos.consultar
  movimentação concluída                 MOVIMENTACAO_CONCLUIDA    INFORMATIVA  movimentacoes.consultar
  atividade atribuída                    ATIVIDADE_ATRIBUIDA       MÉDIA        somente o responsável
  permissões alteradas                   PERMISSOES_ALTERADAS      MÉDIA        somente o funcionário
```

- **Sino:** `GET /api/v4/notificacoes/contador`, a cada 60 s e após cada ação.
- **Central:** `GET /api/v4/notificacoes?prioridade=&leitura=&situacao=`.
- **Leitura:** `POST /api/v4/notificacoes/{id}/ler` ou `POST /api/v4/notificacoes/ler-todas`. A leitura é registrada por usuário (`notificacoes_leituras`).
- **Resolução:** uma pendência corrigida (ex.: o bovino foi alocado) é marcada como **resolvida** automaticamente. Nada é apagado.
