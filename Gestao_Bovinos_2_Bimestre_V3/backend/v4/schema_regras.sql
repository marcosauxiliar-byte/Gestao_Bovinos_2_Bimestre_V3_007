-- =====================================================================
-- Gestão de Bovinos V4 — modelagem relacional
-- Parte 2/2: regras de integridade no próprio banco (triggers).
--
-- Divisão de responsabilidades (revisão da Etapa 2):
--   * Banco (este arquivo): invariantes que nunca podem ser violadas, mesmo
--     por acesso direto ao arquivo: exclusão proibida, Regra 1, pasto só por
--     movimentação, capacidade, máquina de estados, isolamento, histórico e
--     auditoria.
--   * Serviços Python: validações de entrada, permissões e regras que exigem
--     mensagens detalhadas (critérios de vacina, intervalos, duplicidades).
--
-- Aplicada DEPOIS de schema_tabelas.sql. Na migração, os dados legados são
-- carregados antes destas regras e validados em seguida (ver migrar_v3_para_v4.py).
--
-- "Hoje" segue o horário de Brasília (UTC-3, sem horário de verão desde 2019):
--   date('now','-3 hours')
-- =====================================================================

-- =====================================================================
-- 1. PROIBIÇÃO DE EXCLUSÃO DEFINITIVA
-- =====================================================================
CREATE TRIGGER tr_proibir_delete_fazendas      BEFORE DELETE ON fazendas      BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative a fazenda'); END;
CREATE TRIGGER tr_proibir_delete_usuarios      BEFORE DELETE ON usuarios      BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative o usuário'); END;
CREATE TRIGGER tr_proibir_delete_convites      BEFORE DELETE ON convites      BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: cancele o convite'); END;
CREATE TRIGGER tr_proibir_delete_pastos        BEFORE DELETE ON pastos        BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative o pasto'); END;
CREATE TRIGGER tr_proibir_delete_bovinos       BEFORE DELETE ON bovinos       BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative o bovino ou registre a baixa'); END;
CREATE TRIGGER tr_proibir_delete_movimentacoes BEFORE DELETE ON movimentacoes BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: estorne a movimentação'); END;
CREATE TRIGGER tr_proibir_delete_tipos_vacina  BEFORE DELETE ON tipos_vacina  BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative o tipo de vacina'); END;
CREATE TRIGGER tr_proibir_delete_vacinacoes    BEFORE DELETE ON vacinacoes    BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: cancele o agendamento ou anule a aplicação'); END;
CREATE TRIGGER tr_proibir_delete_medicamentos  BEFORE DELETE ON medicamentos  BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative o medicamento'); END;
CREATE TRIGGER tr_proibir_delete_manejos       BEFORE DELETE ON manejos       BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: anule o manejo'); END;
CREATE TRIGGER tr_proibir_delete_atividades    BEFORE DELETE ON atividades    BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: cancele a atividade'); END;
CREATE TRIGGER tr_proibir_delete_retificacoes  BEFORE DELETE ON retificacoes  BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida'); END;
CREATE TRIGGER tr_proibir_delete_historico     BEFORE DELETE ON historico     BEGIN SELECT RAISE(ABORT, 'Histórico é imutável'); END;
CREATE TRIGGER tr_proibir_delete_auditoria     BEFORE DELETE ON auditoria     BEGIN SELECT RAISE(ABORT, 'Auditoria é imutável'); END;
CREATE TRIGGER tr_proibir_delete_perfis        BEFORE DELETE ON perfis        BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida'); END;
CREATE TRIGGER tr_proibir_delete_permissoes    BEFORE DELETE ON permissoes    BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida'); END;
CREATE TRIGGER tr_proibir_delete_legado        BEFORE DELETE ON legado_registros_v3      BEGIN SELECT RAISE(ABORT, 'Legado da V3 é imutável'); END;
CREATE TRIGGER tr_proibir_delete_inconsist     BEFORE DELETE ON migracao_inconsistencias BEGIN SELECT RAISE(ABORT, 'Relatório de migração é imutável'); END;
CREATE TRIGGER tr_proibir_delete_migr_exec     BEFORE DELETE ON migracao_execucoes       BEGIN SELECT RAISE(ABORT, 'Relatório de migração é imutável'); END;
CREATE TRIGGER tr_proibir_delete_func_perm     BEFORE DELETE ON funcionario_permissoes   BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: revogue a permissão'); END;
CREATE TRIGGER tr_proibir_delete_funcionarios  BEFORE DELETE ON funcionarios   BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: inative o funcionário'); END;
CREATE TRIGGER tr_proibir_delete_notificacoes  BEFORE DELETE ON notificacoes   BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida: notificações são resolvidas, não apagadas'); END;
CREATE TRIGGER tr_proibir_delete_notif_leitura BEFORE DELETE ON notificacoes_leituras BEGIN SELECT RAISE(ABORT, 'Exclusão definitiva proibida'); END;

-- Registros de evento imutáveis
CREATE TRIGGER tr_imutavel_historico     BEFORE UPDATE ON historico     BEGIN SELECT RAISE(ABORT, 'Histórico é imutável'); END;
CREATE TRIGGER tr_imutavel_auditoria     BEFORE UPDATE ON auditoria     BEGIN SELECT RAISE(ABORT, 'Auditoria é imutável'); END;
CREATE TRIGGER tr_imutavel_movimentacoes BEFORE UPDATE ON movimentacoes BEGIN SELECT RAISE(ABORT, 'Movimentação é imutável: registre um estorno'); END;
CREATE TRIGGER tr_imutavel_legado        BEFORE UPDATE ON legado_registros_v3      BEGIN SELECT RAISE(ABORT, 'Legado da V3 é imutável'); END;
CREATE TRIGGER tr_imutavel_inconsist     BEFORE UPDATE ON migracao_inconsistencias BEGIN SELECT RAISE(ABORT, 'Relatório de migração é imutável'); END;

-- =====================================================================
-- 2. ISOLAMENTO: id e fazenda_id nunca mudam
-- =====================================================================
CREATE TRIGGER tr_chave_fixa_fazendas     BEFORE UPDATE OF id ON fazendas WHEN NEW.id IS NOT OLD.id BEGIN SELECT RAISE(ABORT, 'Identificador imutável'); END;
CREATE TRIGGER tr_chave_fixa_usuarios     BEFORE UPDATE OF id, fazenda_id ON usuarios     WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_convites     BEFORE UPDATE OF id, fazenda_id ON convites     WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_pastos       BEFORE UPDATE OF id, fazenda_id ON pastos       WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_bovinos      BEFORE UPDATE OF id, fazenda_id ON bovinos      WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_tipos_vacina BEFORE UPDATE OF id, fazenda_id ON tipos_vacina WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_vacinacoes   BEFORE UPDATE OF id, fazenda_id ON vacinacoes   WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_medicamentos BEFORE UPDATE OF id, fazenda_id ON medicamentos WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_manejos      BEFORE UPDATE OF id, fazenda_id ON manejos      WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_funcionarios BEFORE UPDATE OF id, fazenda_id ON funcionarios WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;
CREATE TRIGGER tr_chave_fixa_atividades   BEFORE UPDATE OF id, fazenda_id ON atividades   WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id BEGIN SELECT RAISE(ABORT, 'Identificador e fazenda são imutáveis'); END;

-- Registros com fonte MIGRACAO_V3 só podem ser criados pela migração
-- (que carrega os dados ANTES destas regras). Impede contornar validações.
CREATE TRIGGER tr_fonte_bovinos      BEFORE INSERT ON bovinos      WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_pastos       BEFORE INSERT ON pastos       WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_movimentacoes BEFORE INSERT ON movimentacoes WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_tipos_vacina BEFORE INSERT ON tipos_vacina WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_vacinacoes   BEFORE INSERT ON vacinacoes   WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_medicamentos BEFORE INSERT ON medicamentos WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_manejos      BEFORE INSERT ON manejos      WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_atividades   BEFORE INSERT ON atividades   WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_historico    BEFORE INSERT ON historico    WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_usuarios     BEFORE INSERT ON usuarios     WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_fazendas     BEFORE INSERT ON fazendas     WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_convites     BEFORE INSERT ON convites     WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;
CREATE TRIGGER tr_fonte_funcionarios BEFORE INSERT ON funcionarios WHEN NEW.fonte <> 'SISTEMA' BEGIN SELECT RAISE(ABORT, 'Fonte de dados inválida'); END;

-- =====================================================================
-- 3. USUÁRIOS
-- =====================================================================
-- A fazenda não pode ficar sem gerente ativo.
CREATE TRIGGER tr_usuarios_ultimo_gerente BEFORE UPDATE OF ativo, perfil ON usuarios
WHEN OLD.perfil = 'gerente' AND OLD.ativo = 1 AND (NEW.ativo = 0 OR NEW.perfil <> 'gerente')
 AND NOT EXISTS (SELECT 1 FROM usuarios u WHERE u.fazenda_id = OLD.fazenda_id AND u.perfil = 'gerente'
                 AND u.ativo = 1 AND u.id <> OLD.id)
BEGIN SELECT RAISE(ABORT, 'A fazenda precisa de ao menos um gerente ativo'); END;

-- Permissão específica: só para funcionário (nunca para a conta de um
-- gerente) e só permissões delegáveis.
CREATE TRIGGER tr_func_permissoes_validar_ins BEFORE INSERT ON funcionario_permissoes
BEGIN
  SELECT RAISE(ABORT, 'O gerente possui todas as permissões; permissões específicas valem só para funcionários')
   WHERE EXISTS (SELECT 1 FROM funcionarios f JOIN usuarios u ON u.id = f.usuario_id
                 WHERE f.id = NEW.funcionario_id AND u.perfil = 'gerente');
  SELECT RAISE(ABORT, 'Esta permissão é exclusiva do gerente e não pode ser concedida')
   WHERE NEW.concedida = 1 AND NOT EXISTS (SELECT 1 FROM permissoes p WHERE p.codigo = NEW.permissao AND p.delegavel = 1);
END;
CREATE TRIGGER tr_func_permissoes_validar_upd BEFORE UPDATE ON funcionario_permissoes
BEGIN
  SELECT RAISE(ABORT, 'Funcionário, fazenda e permissão são imutáveis')
   WHERE NEW.funcionario_id IS NOT OLD.funcionario_id OR NEW.fazenda_id IS NOT OLD.fazenda_id
      OR NEW.permissao IS NOT OLD.permissao;
  SELECT RAISE(ABORT, 'Esta permissão é exclusiva do gerente e não pode ser concedida')
   WHERE NEW.concedida = 1 AND NOT EXISTS (SELECT 1 FROM permissoes p WHERE p.codigo = NEW.permissao AND p.delegavel = 1);
END;

-- A conta vinculada ao funcionário não pode ser trocada por outra.
CREATE TRIGGER tr_funcionarios_conta_fixa BEFORE UPDATE OF usuario_id ON funcionarios
WHEN OLD.usuario_id IS NOT NULL AND NEW.usuario_id IS NOT OLD.usuario_id
BEGIN SELECT RAISE(ABORT, 'A conta de acesso vinculada ao funcionário não pode ser trocada'); END;

-- Revogar o acesso (ou inativar o funcionário) inativa a conta; o trigger
-- tr_usuarios_revogar_sessoes encerra as sessões abertas no mesmo instante.
-- Convites ainda não aceitos do funcionário são cancelados.
CREATE TRIGGER tr_funcionarios_revogar_acesso AFTER UPDATE OF acesso_sistema, ativo ON funcionarios
WHEN NEW.acesso_sistema = 0
BEGIN
  UPDATE usuarios SET ativo = 0, inativado_em = strftime('%Y-%m-%dT%H:%M:%SZ','now'),
         inativado_por = NEW.atualizado_por,
         motivo_inativacao = CASE WHEN NEW.ativo = 0 THEN 'Funcionário inativado: ' || NEW.motivo_inativacao
                                  ELSE 'Acesso ao sistema revogado pelo gerente' END,
         atualizado_em = strftime('%Y-%m-%dT%H:%M:%SZ','now'), atualizado_por = NEW.atualizado_por
   WHERE id = NEW.usuario_id AND ativo = 1;
  UPDATE convites SET cancelado_em = strftime('%Y-%m-%dT%H:%M:%SZ','now'), cancelado_por = NEW.atualizado_por
   WHERE funcionario_id = NEW.id AND usado_em IS NULL AND cancelado_em IS NULL;
END;

-- Uma conta só volta a acessar se o funcionário tiver acesso concedido.
CREATE TRIGGER tr_usuarios_reativar_exige_acesso BEFORE UPDATE OF ativo ON usuarios
WHEN OLD.ativo = 0 AND NEW.ativo = 1
 AND EXISTS (SELECT 1 FROM funcionarios f WHERE f.usuario_id = NEW.id AND f.acesso_sistema = 0)
BEGIN SELECT RAISE(ABORT, 'Conceda o acesso ao sistema pelo cadastro do funcionário'); END;

-- Inativar a fazenda encerra as sessões dos funcionários (o gerente mantém
-- acesso somente para consulta e reativação).
CREATE TRIGGER tr_fazendas_inativar_revoga_sessoes AFTER UPDATE OF ativo ON fazendas
WHEN OLD.ativo = 1 AND NEW.ativo = 0
BEGIN
  UPDATE sessoes SET revogada_em = strftime('%Y-%m-%dT%H:%M:%SZ','now'), motivo_revogacao = 'ADMINISTRATIVO'
   WHERE revogada_em IS NULL
     AND usuario_id IN (SELECT id FROM usuarios WHERE fazenda_id = NEW.id AND perfil <> 'gerente');
END;

-- Inativar usuário revoga imediatamente as sessões abertas.
CREATE TRIGGER tr_usuarios_revogar_sessoes AFTER UPDATE OF ativo ON usuarios
WHEN OLD.ativo = 1 AND NEW.ativo = 0
BEGIN
  UPDATE sessoes SET revogada_em = strftime('%Y-%m-%dT%H:%M:%SZ','now'), motivo_revogacao = 'USUARIO_INATIVADO'
   WHERE usuario_id = NEW.id AND revogada_em IS NULL;
END;

-- =====================================================================
-- 4. BOVINOS — Regra 1 e estados
-- =====================================================================
-- REGRA 1: cadastro inicial sempre sem pasto, ativo e vivo.
CREATE TRIGGER tr_bovinos_cadastro_inicial BEFORE INSERT ON bovinos
BEGIN
  SELECT RAISE(ABORT, 'Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial')
   WHERE NEW.pasto_id IS NOT NULL;
  SELECT RAISE(ABORT, 'Todo bovino novo deve ser cadastrado ativo e na condição VIVO')
   WHERE NEW.ativo <> 1 OR NEW.condicao <> 'VIVO';
  SELECT RAISE(ABORT, 'Informe identificação, sexo, raça, nascimento, peso e usuário responsável')
   WHERE NEW.sexo IS NULL OR NEW.raca IS NULL OR trim(NEW.raca) = '' OR NEW.data_nascimento IS NULL
      OR NEW.peso_kg IS NULL OR NEW.criado_por IS NULL;
  SELECT RAISE(ABORT, 'A data de nascimento não pode ser posterior à data atual')
   WHERE NEW.data_nascimento > date('now','-3 hours');
END;

-- O pasto só muda por meio de uma movimentação (módulo Movimentação de Pastos).
-- A movimentação é inserida primeiro e o trigger tr_mov_aplicar atualiza o bovino.
CREATE TRIGGER tr_bovinos_pasto_somente_por_movimentacao BEFORE UPDATE OF pasto_id ON bovinos
WHEN NEW.pasto_id IS NOT OLD.pasto_id
 AND NEW.pasto_id IS NOT (SELECT m.pasto_destino_id FROM movimentacoes m
                          WHERE m.bovino_id = NEW.id ORDER BY m.rowid DESC LIMIT 1)
BEGIN SELECT RAISE(ABORT, 'O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos'); END;

-- Nascimento editado também não pode ficar no futuro.
CREATE TRIGGER tr_bovinos_nascimento_futuro BEFORE UPDATE OF data_nascimento ON bovinos
WHEN NEW.data_nascimento > date('now','-3 hours')
BEGIN SELECT RAISE(ABORT, 'A data de nascimento não pode ser posterior à data atual'); END;

-- Data de baixa não pode estar no futuro.
CREATE TRIGGER tr_bovinos_baixa_futura BEFORE UPDATE OF data_baixa ON bovinos
WHEN NEW.data_baixa > date('now','-3 hours')
BEGIN SELECT RAISE(ABORT, 'A data da baixa não pode ser posterior à data atual'); END;

-- Venda e morte não são desfeitas por edição comum: exigem retificação
-- autorizada pelo gerente (decisão de negócio da Etapa 2).
CREATE TRIGGER tr_bovinos_baixa_irreversivel BEFORE UPDATE OF condicao ON bovinos
WHEN OLD.condicao <> 'VIVO' AND NEW.condicao IS NOT OLD.condicao
 AND NOT EXISTS (SELECT 1 FROM retificacoes r
                 WHERE r.entidade = 'bovinos' AND r.registro_id = NEW.id AND r.campo = 'condicao'
                   AND r.valor_anterior = OLD.condicao AND r.valor_novo = NEW.condicao AND r.aplicada_em IS NULL)
BEGIN SELECT RAISE(ABORT, 'Venda ou morte só pode ser desfeita por retificação autorizada pelo gerente'); END;

-- Identificação (brinco) só muda com retificação autorizada.
CREATE TRIGGER tr_bovinos_identificacao_fixa BEFORE UPDATE OF identificacao ON bovinos
WHEN NEW.identificacao IS NOT OLD.identificacao
 AND NOT EXISTS (SELECT 1 FROM retificacoes r
                 WHERE r.entidade = 'bovinos' AND r.registro_id = NEW.id AND r.campo = 'identificacao'
                   AND r.valor_anterior = OLD.identificacao AND r.valor_novo = NEW.identificacao
                   AND r.aplicada_em IS NULL)
BEGIN SELECT RAISE(ABORT, 'A identificação do bovino só pode ser corrigida por retificação autorizada'); END;

-- Marca a retificação como aplicada (uso único).
CREATE TRIGGER tr_bovinos_retificacao_aplicada AFTER UPDATE OF condicao, identificacao ON bovinos
BEGIN
  UPDATE retificacoes SET aplicada_em = strftime('%Y-%m-%dT%H:%M:%SZ','now')
   WHERE entidade = 'bovinos' AND registro_id = NEW.id AND aplicada_em IS NULL
     AND ((campo = 'condicao' AND OLD.condicao <> NEW.condicao
           AND valor_anterior = OLD.condicao AND valor_novo = NEW.condicao)
       OR (campo = 'identificacao' AND OLD.identificacao IS NOT NEW.identificacao
           AND valor_anterior = OLD.identificacao AND valor_novo = NEW.identificacao));
END;

-- =====================================================================
-- 5. RETIFICAÇÕES
-- =====================================================================
CREATE TRIGGER tr_retificacoes_validar BEFORE INSERT ON retificacoes
BEGIN
  SELECT RAISE(ABORT, 'Retificação deve ser autorizada por gerente ativo da mesma fazenda')
   WHERE NOT EXISTS (SELECT 1 FROM usuarios u WHERE u.id = NEW.autorizado_por AND u.fazenda_id = NEW.fazenda_id
                     AND u.perfil = 'gerente' AND u.ativo = 1);
  SELECT RAISE(ABORT, 'Valor anterior da retificação não confere com o registro atual')
   WHERE (NEW.campo = 'condicao'      AND NEW.valor_anterior IS NOT (SELECT condicao      FROM bovinos WHERE id = NEW.registro_id))
      OR (NEW.campo = 'identificacao' AND NEW.valor_anterior IS NOT (SELECT identificacao FROM bovinos WHERE id = NEW.registro_id));
  SELECT RAISE(ABORT, 'Condição de destino inválida')
   WHERE NEW.campo = 'condicao' AND NEW.valor_novo NOT IN ('VIVO','VENDIDO','MORTO');
END;

CREATE TRIGGER tr_retificacoes_imutavel BEFORE UPDATE ON retificacoes
WHEN OLD.aplicada_em IS NOT NULL OR NEW.aplicada_em IS NULL
  OR NEW.registro_id IS NOT OLD.registro_id OR NEW.campo IS NOT OLD.campo
  OR NEW.valor_anterior IS NOT OLD.valor_anterior OR NEW.valor_novo IS NOT OLD.valor_novo
  OR NEW.motivo IS NOT OLD.motivo OR NEW.autorizado_por IS NOT OLD.autorizado_por
  OR NEW.solicitado_por IS NOT OLD.solicitado_por OR NEW.fazenda_id IS NOT OLD.fazenda_id
BEGIN SELECT RAISE(ABORT, 'Retificação é imutável'); END;

-- =====================================================================
-- 6. PASTOS
-- =====================================================================
CREATE TRIGGER tr_pastos_inativar_ocupado BEFORE UPDATE OF ativo ON pastos
WHEN OLD.ativo = 1 AND NEW.ativo = 0 AND EXISTS (SELECT 1 FROM bovinos b WHERE b.pasto_id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'O pasto possui animais alocados; transfira-os antes de inativar'); END;

CREATE TRIGGER tr_pastos_capacidade_minima BEFORE UPDATE OF capacidade ON pastos
WHEN NEW.capacidade < (SELECT count(*) FROM bovinos b WHERE b.pasto_id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'A capacidade não pode ser menor que a quantidade de animais alocados'); END;

-- =====================================================================
-- 7. MOVIMENTAÇÕES (alocação individual ou em lote — uma linha por animal)
-- =====================================================================
CREATE TRIGGER tr_mov_validar BEFORE INSERT ON movimentacoes
BEGIN
  SELECT RAISE(ABORT, 'Somente bovino ativo e vivo pode ser movimentado')
   WHERE NOT EXISTS (SELECT 1 FROM bovinos b WHERE b.id = NEW.bovino_id AND b.fazenda_id = NEW.fazenda_id
                     AND b.ativo = 1 AND b.condicao = 'VIVO');
  SELECT RAISE(ABORT, 'O pasto de origem não corresponde à posição atual do animal')
   WHERE NEW.pasto_origem_id IS NOT (SELECT b.pasto_id FROM bovinos b WHERE b.id = NEW.bovino_id);
  SELECT RAISE(ABORT, 'Pasto de destino inexistente ou inativo')
   WHERE NEW.pasto_destino_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM pastos p WHERE p.id = NEW.pasto_destino_id
                     AND p.fazenda_id = NEW.fazenda_id AND p.ativo = 1);
  SELECT RAISE(ABORT, 'Capacidade do pasto de destino excedida')
   WHERE NEW.pasto_destino_id IS NOT NULL
     AND (SELECT count(*) FROM bovinos b WHERE b.pasto_id = NEW.pasto_destino_id)
         >= (SELECT p.capacidade FROM pastos p WHERE p.id = NEW.pasto_destino_id);
  SELECT RAISE(ABORT, 'Somente a última movimentação do animal pode ser estornada')
   WHERE NEW.tipo = 'ESTORNO'
     AND NEW.movimentacao_estornada_id IS NOT (SELECT m.id FROM movimentacoes m
                                               WHERE m.bovino_id = NEW.bovino_id ORDER BY m.rowid DESC LIMIT 1);
  SELECT RAISE(ABORT, 'A data da movimentação não pode ser posterior à data atual')
   WHERE NEW.data_movimentacao > date('now','-3 hours');
  SELECT RAISE(ABORT, 'O estorno deve devolver o animal exatamente à posição anterior')
   WHERE NEW.tipo = 'ESTORNO'
     AND EXISTS (SELECT 1 FROM movimentacoes m WHERE m.id = NEW.movimentacao_estornada_id
                 AND (m.tipo IN ('ESTORNO','MIGRACAO')
                      OR NEW.pasto_origem_id  IS NOT m.pasto_destino_id
                      OR NEW.pasto_destino_id IS NOT m.pasto_origem_id));
END;

-- Aplica a movimentação ao bovino e registra no histórico
-- (a primeira entrada em pasto é registrada como PRIMEIRA_ALOCACAO).
CREATE TRIGGER tr_mov_aplicar AFTER INSERT ON movimentacoes
BEGIN
  UPDATE bovinos
     SET pasto_id = NEW.pasto_destino_id,
         atualizado_em = strftime('%Y-%m-%dT%H:%M:%SZ','now'),
         atualizado_por = NEW.registrado_por
   WHERE id = NEW.bovino_id;
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id,
                         usuario_id, responsavel_email, ocorrido_em)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id,
          CASE WHEN NEW.tipo = 'ALOCACAO'
                AND NOT EXISTS (SELECT 1 FROM movimentacoes m WHERE m.bovino_id = NEW.bovino_id
                                AND m.id <> NEW.id AND m.pasto_destino_id IS NOT NULL)
               THEN 'PRIMEIRA_ALOCACAO' ELSE 'MOVIMENTACAO_' || NEW.tipo END,
          coalesce((SELECT nome FROM pastos WHERE id = NEW.pasto_origem_id), 'Sem pasto') || ' → ' ||
          coalesce((SELECT nome FROM pastos WHERE id = NEW.pasto_destino_id), 'Sem pasto') ||
          coalesce(' (' || NEW.motivo || ')', ''),
          'movimentacoes', NEW.id, NEW.registrado_por,
          (SELECT email FROM usuarios WHERE id = NEW.registrado_por), NEW.ocorrido_em);
END;

-- =====================================================================
-- 8. VACINAÇÕES
-- =====================================================================
CREATE TRIGGER tr_vacinacoes_validar_insert BEFORE INSERT ON vacinacoes
BEGIN
  SELECT RAISE(ABORT, 'Nova vacinação deve ser PENDENTE (agendamento) ou APLICADA')
   WHERE NEW.status NOT IN ('PENDENTE','APLICADA');
  SELECT RAISE(ABORT, 'Somente bovino ativo e vivo pode ser vacinado')
   WHERE NOT EXISTS (SELECT 1 FROM bovinos b WHERE b.id = NEW.bovino_id AND b.ativo = 1 AND b.condicao = 'VIVO');
  SELECT RAISE(ABORT, 'Tipo de vacina inativo')
   WHERE NOT EXISTS (SELECT 1 FROM tipos_vacina t WHERE t.id = NEW.tipo_vacina_id AND t.ativo = 1);
  SELECT RAISE(ABORT, 'Data de aplicação futura')
   WHERE NEW.data_aplicacao > date('now','-3 hours');
  SELECT RAISE(ABORT, 'Existe agendamento pendente para esta vacina; registre a aplicação nele')
   WHERE NEW.status = 'APLICADA'
     AND EXISTS (SELECT 1 FROM vacinacoes v WHERE v.bovino_id = NEW.bovino_id
                 AND v.tipo_vacina_id = NEW.tipo_vacina_id AND v.status = 'PENDENTE');
  SELECT RAISE(ABORT, 'A retificação deve referenciar uma aplicação ANULADA do mesmo animal e vacina')
   WHERE NEW.retifica_vacinacao_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM vacinacoes v WHERE v.id = NEW.retifica_vacinacao_id AND v.status = 'ANULADA'
                     AND v.bovino_id = NEW.bovino_id AND v.tipo_vacina_id = NEW.tipo_vacina_id);
  SELECT RAISE(ABORT, 'Informe o usuário responsável')
   WHERE NEW.criado_por IS NULL;
END;

-- Transições permitidas: PENDENTE->PENDENTE (reagendar), PENDENTE->APLICADA,
-- PENDENTE->CANCELADA, APLICADA->ANULADA. CANCELADA e ANULADA são finais.
CREATE TRIGGER tr_vacinacoes_transicao BEFORE UPDATE ON vacinacoes
BEGIN
  SELECT RAISE(ABORT, 'Animal, vacina, origem e autoria da vacinação são imutáveis')
   WHERE NEW.bovino_id IS NOT OLD.bovino_id OR NEW.tipo_vacina_id IS NOT OLD.tipo_vacina_id
      OR NEW.fonte IS NOT OLD.fonte OR NEW.criado_em IS NOT OLD.criado_em OR NEW.criado_por IS NOT OLD.criado_por
      OR NEW.retifica_vacinacao_id IS NOT OLD.retifica_vacinacao_id;
  SELECT RAISE(ABORT, 'Transição de status de vacinação não permitida')
   WHERE NOT ((OLD.status = 'PENDENTE' AND NEW.status IN ('PENDENTE','APLICADA','CANCELADA'))
           OR (OLD.status = 'APLICADA' AND NEW.status IN ('APLICADA','ANULADA')));
  SELECT RAISE(ABORT, 'Aplicação registrada não pode ser editada; anule e lance uma retificação')
   WHERE OLD.status = 'APLICADA'
     AND (NEW.data_aplicacao IS NOT OLD.data_aplicacao OR NEW.dose IS NOT OLD.dose
          OR NEW.lote_produto IS NOT OLD.lote_produto OR NEW.aplicado_por IS NOT OLD.aplicado_por);
  SELECT RAISE(ABORT, 'Data de aplicação futura')
   WHERE NEW.status = 'APLICADA' AND NEW.data_aplicacao > date('now','-3 hours');
  SELECT RAISE(ABORT, 'Somente bovino ativo e vivo pode receber aplicação')
   WHERE OLD.status = 'PENDENTE' AND NEW.status = 'APLICADA'
     AND NOT EXISTS (SELECT 1 FROM bovinos b WHERE b.id = NEW.bovino_id AND b.ativo = 1 AND b.condicao = 'VIVO');
  SELECT RAISE(ABORT, 'Informe o usuário responsável pela alteração')
   WHERE NEW.atualizado_por IS NULL;
END;

-- =====================================================================
-- 9. MANEJOS (somente anulação auditada após o registro)
-- =====================================================================
CREATE TRIGGER tr_manejos_validar_insert BEFORE INSERT ON manejos
BEGIN
  SELECT RAISE(ABORT, 'Bovino com cadastro inativo não recebe manejo')
   WHERE NOT EXISTS (SELECT 1 FROM bovinos b WHERE b.id = NEW.bovino_id AND b.ativo = 1);
  SELECT RAISE(ABORT, 'Data de manejo futura')
   WHERE NEW.data_manejo > date('now','-3 hours');
  SELECT RAISE(ABORT, 'Medicamento inativo')
   WHERE NEW.medicamento_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM medicamentos m WHERE m.id = NEW.medicamento_id AND m.ativo = 1);
  SELECT RAISE(ABORT, 'Manejo novo deve ter status REGISTRADO')
   WHERE NEW.status <> 'REGISTRADO';
  SELECT RAISE(ABORT, 'A retificação deve referenciar um manejo ANULADO do mesmo animal')
   WHERE NEW.retifica_manejo_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM manejos x WHERE x.id = NEW.retifica_manejo_id
                     AND x.status = 'ANULADO' AND x.bovino_id = NEW.bovino_id);
END;

CREATE TRIGGER tr_manejos_somente_anulacao BEFORE UPDATE ON manejos
WHEN NOT (OLD.status = 'REGISTRADO' AND NEW.status = 'ANULADO')
  OR NEW.bovino_id IS NOT OLD.bovino_id OR NEW.categoria IS NOT OLD.categoria
  OR NEW.descricao IS NOT OLD.descricao OR NEW.data_manejo IS NOT OLD.data_manejo
  OR NEW.medicamento_id IS NOT OLD.medicamento_id OR NEW.dose IS NOT OLD.dose
  OR NEW.unidade_dose IS NOT OLD.unidade_dose OR NEW.via_aplicacao IS NOT OLD.via_aplicacao
  OR NEW.registrado_por IS NOT OLD.registrado_por OR NEW.responsavel_email IS NOT OLD.responsavel_email
  OR NEW.retifica_manejo_id IS NOT OLD.retifica_manejo_id OR NEW.fonte IS NOT OLD.fonte
  OR NEW.criado_em IS NOT OLD.criado_em OR NEW.anulado_por IS NULL
BEGIN SELECT RAISE(ABORT, 'Manejo registrado não pode ser editado; apenas anulado com motivo'); END;

-- =====================================================================
-- 10. ATIVIDADES
-- =====================================================================
CREATE TRIGGER tr_atividades_validar_insert BEFORE INSERT ON atividades
BEGIN
  -- Nova atividade: PENDENTE (distribuída) ou CONCLUIDA (lançamento de algo já realizado).
  SELECT RAISE(ABORT, 'Atividade nova deve ser pendente ou já realizada') WHERE NEW.status = 'CANCELADA';
  SELECT RAISE(ABORT, 'Responsável inexistente ou inativo')
   WHERE NOT EXISTS (SELECT 1 FROM funcionarios f WHERE f.id = NEW.responsavel_id
                     AND f.fazenda_id = NEW.fazenda_id AND f.ativo = 1);
  SELECT RAISE(ABORT, 'Funcionário executor inexistente ou inativo')
   WHERE NEW.executado_por IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM funcionarios f WHERE f.id = NEW.executado_por
                     AND f.fazenda_id = NEW.fazenda_id AND f.ativo = 1);
  SELECT RAISE(ABORT, 'A data de execução não pode ser futura') WHERE NEW.data_execucao > date('now','-3 hours');
END;

-- Quem executou deve ser funcionário ativo; a execução não pode ser futura.
CREATE TRIGGER tr_atividades_execucao BEFORE UPDATE OF executado_por, data_execucao ON atividades
WHEN NEW.executado_por IS NOT NULL AND OLD.status = 'PENDENTE'
BEGIN
  SELECT RAISE(ABORT, 'Funcionário executor inexistente ou inativo')
   WHERE NOT EXISTS (SELECT 1 FROM funcionarios f WHERE f.id = NEW.executado_por
                     AND f.fazenda_id = NEW.fazenda_id AND f.ativo = 1);
  SELECT RAISE(ABORT, 'A data de execução não pode ser futura') WHERE NEW.data_execucao > date('now','-3 hours');
END;

CREATE TRIGGER tr_atividades_final_imutavel BEFORE UPDATE ON atividades
WHEN OLD.status <> 'PENDENTE'
BEGIN SELECT RAISE(ABORT, 'Atividade concluída ou cancelada é imutável'); END;

-- =====================================================================
-- 11. CADASTROS DE REFERÊNCIA — não usar itens inativos em novos vínculos
--     (validado nos triggers de movimentação, vacinação e manejo acima)
-- =====================================================================

-- =====================================================================
-- 12. HISTÓRICO DE NEGÓCIO (gerado pelo banco, independe da aplicação)
-- =====================================================================
CREATE TRIGGER tr_hist_bovino_cadastro AFTER INSERT ON bovinos
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.id, 'CADASTRO',
          'Bovino ' || NEW.identificacao || ' cadastrado — pendente de alocação', 'bovinos', NEW.id,
          NEW.criado_por, (SELECT email FROM usuarios WHERE id = NEW.criado_por));
END;

CREATE TRIGGER tr_hist_bovino_dados AFTER UPDATE ON bovinos
WHEN NEW.marca IS NOT OLD.marca OR NEW.sexo IS NOT OLD.sexo OR NEW.raca IS NOT OLD.raca
  OR NEW.data_nascimento IS NOT OLD.data_nascimento OR NEW.peso_kg IS NOT OLD.peso_kg
  OR NEW.identificacao IS NOT OLD.identificacao
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.id, 'CADASTRO_ALTERADO',
          'Alterado: ' || trim(
            CASE WHEN NEW.identificacao   IS NOT OLD.identificacao   THEN 'identificação '  ELSE '' END ||
            CASE WHEN NEW.marca           IS NOT OLD.marca           THEN 'marca '          ELSE '' END ||
            CASE WHEN NEW.sexo            IS NOT OLD.sexo            THEN 'sexo '           ELSE '' END ||
            CASE WHEN NEW.raca            IS NOT OLD.raca            THEN 'raça '           ELSE '' END ||
            CASE WHEN NEW.data_nascimento IS NOT OLD.data_nascimento THEN 'nascimento '     ELSE '' END ||
            CASE WHEN NEW.peso_kg         IS NOT OLD.peso_kg         THEN 'peso ('  || coalesce(OLD.peso_kg,'—') || ' → ' || coalesce(NEW.peso_kg,'—') || ' kg) ' ELSE '' END),
          'bovinos', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;

CREATE TRIGGER tr_hist_bovino_condicao AFTER UPDATE OF condicao ON bovinos
WHEN NEW.condicao IS NOT OLD.condicao
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.id,
          CASE WHEN OLD.condicao <> 'VIVO' THEN 'RETIFICACAO_CONDICAO'
               WHEN NEW.condicao = 'VENDIDO' THEN 'BAIXA_VENDA' ELSE 'BAIXA_MORTE' END,
          OLD.condicao || ' → ' || NEW.condicao || coalesce(' em ' || NEW.data_baixa, '') || coalesce(': ' || NEW.motivo_baixa, ''),
          'bovinos', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;

CREATE TRIGGER tr_hist_bovino_ativo AFTER UPDATE OF ativo ON bovinos
WHEN NEW.ativo IS NOT OLD.ativo
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.id,
          CASE NEW.ativo WHEN 0 THEN 'CADASTRO_INATIVADO' ELSE 'CADASTRO_REATIVADO' END,
          coalesce(NEW.motivo_inativacao, 'Cadastro reativado'),
          'bovinos', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;

CREATE TRIGGER tr_hist_vacinacao_insert AFTER INSERT ON vacinacoes
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id,
          CASE NEW.status WHEN 'PENDENTE' THEN 'VACINA_AGENDADA' ELSE 'VACINA_APLICADA' END,
          (SELECT nome FROM tipos_vacina WHERE id = NEW.tipo_vacina_id) || ' — ' ||
          coalesce(NEW.data_aplicacao, NEW.data_prevista) ||
          CASE WHEN NEW.retifica_vacinacao_id IS NOT NULL THEN ' (retificação)' ELSE '' END,
          'vacinacoes', NEW.id, NEW.criado_por, (SELECT email FROM usuarios WHERE id = NEW.criado_por));
END;

CREATE TRIGGER tr_hist_vacinacao_status AFTER UPDATE OF status ON vacinacoes
WHEN NEW.status IS NOT OLD.status
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id,
          CASE NEW.status WHEN 'APLICADA' THEN 'VACINA_APLICADA' WHEN 'CANCELADA' THEN 'VACINA_CANCELADA'
                          ELSE 'VACINA_ANULADA' END,
          (SELECT nome FROM tipos_vacina WHERE id = NEW.tipo_vacina_id) ||
          coalesce(' — ' || NEW.data_aplicacao, '') || coalesce(' — motivo: ' || NEW.motivo_cancelamento, ''),
          'vacinacoes', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;

CREATE TRIGGER tr_hist_manejo_insert AFTER INSERT ON manejos
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id, 'MANEJO',
          NEW.categoria || ': ' || NEW.descricao || ' — ' || NEW.data_manejo,
          'manejos', NEW.id, NEW.registrado_por, (SELECT email FROM usuarios WHERE id = NEW.registrado_por));
END;

CREATE TRIGGER tr_hist_manejo_anulado AFTER UPDATE OF status ON manejos
WHEN NEW.status = 'ANULADO' AND OLD.status = 'REGISTRADO'
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id, 'MANEJO_ANULADO',
          NEW.categoria || ': ' || NEW.descricao || ' — motivo: ' || NEW.motivo_anulacao,
          'manejos', NEW.id, NEW.anulado_por, (SELECT email FROM usuarios WHERE id = NEW.anulado_por));
END;

-- Cadastros sem animal (pastos, vacinas, medicamentos, atividades) também
-- aparecem no histórico, como na V3.
CREATE TRIGGER tr_hist_pasto_insert AFTER INSERT ON pastos
BEGIN
  INSERT INTO historico (id, fazenda_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, 'PASTO_CADASTRADO', NEW.nome || ' (capacidade ' || NEW.capacidade || ')',
          'pastos', NEW.id, NEW.criado_por, (SELECT email FROM usuarios WHERE id = NEW.criado_por));
END;
CREATE TRIGGER tr_hist_pasto_ativo AFTER UPDATE OF ativo ON pastos WHEN NEW.ativo IS NOT OLD.ativo
BEGIN
  INSERT INTO historico (id, fazenda_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, CASE NEW.ativo WHEN 0 THEN 'PASTO_INATIVADO' ELSE 'PASTO_REATIVADO' END,
          NEW.nome || coalesce(' — motivo: ' || NEW.motivo_inativacao, ''),
          'pastos', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;
CREATE TRIGGER tr_hist_tipo_vacina_insert AFTER INSERT ON tipos_vacina
BEGIN
  INSERT INTO historico (id, fazenda_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, 'VACINA_CADASTRADA', NEW.nome,
          'tipos_vacina', NEW.id, NEW.criado_por, (SELECT email FROM usuarios WHERE id = NEW.criado_por));
END;
CREATE TRIGGER tr_hist_tipo_vacina_ativo AFTER UPDATE OF ativo ON tipos_vacina WHEN NEW.ativo IS NOT OLD.ativo
BEGIN
  INSERT INTO historico (id, fazenda_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, CASE NEW.ativo WHEN 0 THEN 'VACINA_INATIVADA' ELSE 'VACINA_REATIVADA' END,
          NEW.nome || coalesce(' — motivo: ' || NEW.motivo_inativacao, ''),
          'tipos_vacina', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;
CREATE TRIGGER tr_hist_medicamento_insert AFTER INSERT ON medicamentos
BEGIN
  INSERT INTO historico (id, fazenda_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, 'MEDICAMENTO_CADASTRADO', NEW.nome,
          'medicamentos', NEW.id, NEW.criado_por, (SELECT email FROM usuarios WHERE id = NEW.criado_por));
END;
CREATE TRIGGER tr_hist_medicamento_ativo AFTER UPDATE OF ativo ON medicamentos WHEN NEW.ativo IS NOT OLD.ativo
BEGIN
  INSERT INTO historico (id, fazenda_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, CASE NEW.ativo WHEN 0 THEN 'MEDICAMENTO_INATIVADO' ELSE 'MEDICAMENTO_REATIVADO' END,
          NEW.nome || coalesce(' — motivo: ' || NEW.motivo_inativacao, ''),
          'medicamentos', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;
CREATE TRIGGER tr_hist_atividade_insert AFTER INSERT ON atividades
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id, 'ATIVIDADE_CRIADA',
          NEW.descricao || ' — responsável: ' || coalesce((SELECT nome FROM funcionarios WHERE id = NEW.responsavel_id), NEW.responsavel_email, '—')
          || CASE WHEN NEW.status = 'CONCLUIDA' THEN ' — já realizada por ' || coalesce((SELECT nome FROM funcionarios WHERE id = NEW.executado_por), '—') ELSE '' END,
          'atividades', NEW.id, NEW.criado_por, (SELECT email FROM usuarios WHERE id = NEW.criado_por));
END;
CREATE TRIGGER tr_hist_atividade_status AFTER UPDATE OF status ON atividades WHEN NEW.status IS NOT OLD.status
BEGIN
  INSERT INTO historico (id, fazenda_id, bovino_id, tipo_evento, descricao, entidade, registro_id, usuario_id, responsavel_email)
  VALUES (lower(hex(randomblob(16))), NEW.fazenda_id, NEW.bovino_id,
          CASE NEW.status WHEN 'CONCLUIDA' THEN 'ATIVIDADE_CONCLUIDA' ELSE 'ATIVIDADE_CANCELADA' END,
          NEW.descricao || coalesce(' — motivo: ' || NEW.motivo_cancelamento, '')
          || coalesce(' — executada por ' || (SELECT nome FROM funcionarios WHERE id = NEW.executado_por), ''),
          'atividades', NEW.id, NEW.atualizado_por, (SELECT email FROM usuarios WHERE id = NEW.atualizado_por));
END;

-- =====================================================================
-- 13. AUDITORIA TÉCNICA (antes/depois)
--     A aplicação deve preencher criado_por / atualizado_por em toda escrita.
-- =====================================================================
-- Bovinos
CREATE TRIGGER tr_aud_bovinos_ins AFTER INSERT ON bovinos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'bovinos', NEW.id, 'CRIAR',
          json_object('identificacao',NEW.identificacao,'marca',NEW.marca,'sexo',NEW.sexo,'raca',NEW.raca,
                      'data_nascimento',NEW.data_nascimento,'peso_kg',NEW.peso_kg,'pasto_id',NEW.pasto_id,
                      'condicao',NEW.condicao,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_bovinos_upd AFTER UPDATE ON bovinos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'bovinos', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR'
               WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR'
               WHEN OLD.condicao IS NOT NEW.condicao AND OLD.condicao <> 'VIVO' THEN 'RETIFICAR'
               WHEN OLD.identificacao IS NOT NEW.identificacao THEN 'RETIFICAR'
               ELSE 'ALTERAR' END,
          json_object('identificacao',OLD.identificacao,'marca',OLD.marca,'sexo',OLD.sexo,'raca',OLD.raca,
                      'data_nascimento',OLD.data_nascimento,'peso_kg',OLD.peso_kg,'pasto_id',OLD.pasto_id,
                      'condicao',OLD.condicao,'data_baixa',OLD.data_baixa,'motivo_baixa',OLD.motivo_baixa,
                      'ativo',OLD.ativo,'motivo_inativacao',OLD.motivo_inativacao),
          json_object('identificacao',NEW.identificacao,'marca',NEW.marca,'sexo',NEW.sexo,'raca',NEW.raca,
                      'data_nascimento',NEW.data_nascimento,'peso_kg',NEW.peso_kg,'pasto_id',NEW.pasto_id,
                      'condicao',NEW.condicao,'data_baixa',NEW.data_baixa,'motivo_baixa',NEW.motivo_baixa,
                      'ativo',NEW.ativo,'motivo_inativacao',NEW.motivo_inativacao));
END;

-- Pastos
CREATE TRIGGER tr_aud_pastos_ins AFTER INSERT ON pastos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'pastos', NEW.id, 'CRIAR',
          json_object('nome',NEW.nome,'tipo',NEW.tipo,'capacidade',NEW.capacidade,'area_ha',NEW.area_ha,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_pastos_upd AFTER UPDATE ON pastos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'pastos', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR' WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR' ELSE 'ALTERAR' END,
          json_object('nome',OLD.nome,'tipo',OLD.tipo,'capacidade',OLD.capacidade,'area_ha',OLD.area_ha,'ativo',OLD.ativo,'motivo_inativacao',OLD.motivo_inativacao),
          json_object('nome',NEW.nome,'tipo',NEW.tipo,'capacidade',NEW.capacidade,'area_ha',NEW.area_ha,'ativo',NEW.ativo,'motivo_inativacao',NEW.motivo_inativacao));
END;

-- Tipos de vacina
CREATE TRIGGER tr_aud_tipos_vacina_ins AFTER INSERT ON tipos_vacina
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'tipos_vacina', NEW.id, 'CRIAR',
          json_object('nome',NEW.nome,'sexo_indicado',NEW.sexo_indicado,'idade_indicada',NEW.idade_indicada,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_tipos_vacina_upd AFTER UPDATE ON tipos_vacina
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'tipos_vacina', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR' WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR' ELSE 'ALTERAR' END,
          json_object('nome',OLD.nome,'sexo_indicado',OLD.sexo_indicado,'idade_indicada',OLD.idade_indicada,
                      'idade_minima_meses',OLD.idade_minima_meses,'idade_maxima_meses',OLD.idade_maxima_meses,
                      'intervalo_reforco_dias',OLD.intervalo_reforco_dias,'ativo',OLD.ativo,'motivo_inativacao',OLD.motivo_inativacao),
          json_object('nome',NEW.nome,'sexo_indicado',NEW.sexo_indicado,'idade_indicada',NEW.idade_indicada,
                      'idade_minima_meses',NEW.idade_minima_meses,'idade_maxima_meses',NEW.idade_maxima_meses,
                      'intervalo_reforco_dias',NEW.intervalo_reforco_dias,'ativo',NEW.ativo,'motivo_inativacao',NEW.motivo_inativacao));
END;

-- Medicamentos
CREATE TRIGGER tr_aud_medicamentos_ins AFTER INSERT ON medicamentos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'medicamentos', NEW.id, 'CRIAR',
          json_object('nome',NEW.nome,'principio_ativo',NEW.principio_ativo,'unidade_dose',NEW.unidade_dose,
                      'carencia_carne_dias',NEW.carencia_carne_dias,'carencia_leite_dias',NEW.carencia_leite_dias,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_medicamentos_upd AFTER UPDATE ON medicamentos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'medicamentos', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR' WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR' ELSE 'ALTERAR' END,
          json_object('nome',OLD.nome,'principio_ativo',OLD.principio_ativo,'unidade_dose',OLD.unidade_dose,
                      'carencia_carne_dias',OLD.carencia_carne_dias,'carencia_leite_dias',OLD.carencia_leite_dias,
                      'ativo',OLD.ativo,'motivo_inativacao',OLD.motivo_inativacao),
          json_object('nome',NEW.nome,'principio_ativo',NEW.principio_ativo,'unidade_dose',NEW.unidade_dose,
                      'carencia_carne_dias',NEW.carencia_carne_dias,'carencia_leite_dias',NEW.carencia_leite_dias,
                      'ativo',NEW.ativo,'motivo_inativacao',NEW.motivo_inativacao));
END;

-- Usuários (nunca registra o hash da senha; apenas se foi trocada)
CREATE TRIGGER tr_aud_usuarios_ins AFTER INSERT ON usuarios
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, coalesce(NEW.criado_por, NEW.id), 'usuarios', NEW.id, 'CRIAR',
          json_object('email',NEW.email,'nome',NEW.nome,'perfil',NEW.perfil,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_usuarios_upd AFTER UPDATE OF email, nome, perfil, ativo, senha_hash ON usuarios
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'usuarios', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR' WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR' ELSE 'ALTERAR' END,
          json_object('email',OLD.email,'nome',OLD.nome,'perfil',OLD.perfil,'ativo',OLD.ativo,'motivo_inativacao',OLD.motivo_inativacao),
          json_object('email',NEW.email,'nome',NEW.nome,'perfil',NEW.perfil,'ativo',NEW.ativo,'motivo_inativacao',NEW.motivo_inativacao,
                      'senha_alterada', json(CASE WHEN NEW.senha_hash IS NOT OLD.senha_hash THEN 'true' ELSE 'false' END)));
END;

-- Movimentações
CREATE TRIGGER tr_aud_movimentacoes_ins AFTER INSERT ON movimentacoes
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.registrado_por, 'movimentacoes', NEW.id,
          CASE NEW.tipo WHEN 'ESTORNO' THEN 'CANCELAR' ELSE 'CRIAR' END,
          json_object('bovino_id',NEW.bovino_id,'tipo',NEW.tipo,'pasto_origem_id',NEW.pasto_origem_id,
                      'pasto_destino_id',NEW.pasto_destino_id,'lote_id',NEW.lote_id,'motivo',NEW.motivo,
                      'movimentacao_estornada_id',NEW.movimentacao_estornada_id,'ocorrido_em',NEW.ocorrido_em));
END;

-- Vacinações
CREATE TRIGGER tr_aud_vacinacoes_ins AFTER INSERT ON vacinacoes
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'vacinacoes', NEW.id, 'CRIAR',
          json_object('bovino_id',NEW.bovino_id,'tipo_vacina_id',NEW.tipo_vacina_id,'status',NEW.status,
                      'data_prevista',NEW.data_prevista,'data_aplicacao',NEW.data_aplicacao,
                      'retifica_vacinacao_id',NEW.retifica_vacinacao_id));
END;
CREATE TRIGGER tr_aud_vacinacoes_upd AFTER UPDATE ON vacinacoes
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'vacinacoes', NEW.id,
          CASE NEW.status WHEN OLD.status THEN 'ALTERAR' WHEN 'APLICADA' THEN 'APLICAR'
                          WHEN 'CANCELADA' THEN 'CANCELAR' WHEN 'ANULADA' THEN 'ANULAR' ELSE 'ALTERAR' END,
          json_object('status',OLD.status,'data_prevista',OLD.data_prevista,'data_aplicacao',OLD.data_aplicacao,
                      'dose',OLD.dose,'lote_produto',OLD.lote_produto,'motivo_cancelamento',OLD.motivo_cancelamento),
          json_object('status',NEW.status,'data_prevista',NEW.data_prevista,'data_aplicacao',NEW.data_aplicacao,
                      'dose',NEW.dose,'lote_produto',NEW.lote_produto,'motivo_cancelamento',NEW.motivo_cancelamento));
END;

-- Manejos
CREATE TRIGGER tr_aud_manejos_ins AFTER INSERT ON manejos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.registrado_por, 'manejos', NEW.id, 'CRIAR',
          json_object('bovino_id',NEW.bovino_id,'categoria',NEW.categoria,'descricao',NEW.descricao,
                      'data_manejo',NEW.data_manejo,'medicamento_id',NEW.medicamento_id,'dose',NEW.dose,
                      'unidade_dose',NEW.unidade_dose,'retifica_manejo_id',NEW.retifica_manejo_id));
END;
CREATE TRIGGER tr_aud_manejos_upd AFTER UPDATE ON manejos
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.anulado_por, 'manejos', NEW.id, 'ANULAR',
          json_object('status',OLD.status),
          json_object('status',NEW.status,'motivo_anulacao',NEW.motivo_anulacao));
END;

-- Atividades
CREATE TRIGGER tr_aud_atividades_ins AFTER INSERT ON atividades
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'atividades', NEW.id, 'CRIAR',
          json_object('descricao',NEW.descricao,'responsavel_id',NEW.responsavel_id,'prazo',NEW.prazo,'status',NEW.status,
                      'executado_por',NEW.executado_por,'data_execucao',NEW.data_execucao));
END;
CREATE TRIGGER tr_aud_atividades_upd AFTER UPDATE ON atividades
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'atividades', NEW.id,
          CASE NEW.status WHEN OLD.status THEN 'ALTERAR' WHEN 'CONCLUIDA' THEN 'CONCLUIR' ELSE 'CANCELAR' END,
          json_object('descricao',OLD.descricao,'responsavel_id',OLD.responsavel_id,'prazo',OLD.prazo,'status',OLD.status),
          json_object('descricao',NEW.descricao,'responsavel_id',NEW.responsavel_id,'prazo',NEW.prazo,'status',NEW.status,
                      'motivo_cancelamento',NEW.motivo_cancelamento,'executado_por',NEW.executado_por,
                      'data_execucao',NEW.data_execucao));
END;

-- Retificações
CREATE TRIGGER tr_aud_retificacoes_ins AFTER INSERT ON retificacoes
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.autorizado_por, 'retificacoes', NEW.id, 'RETIFICAR',
          json_object('entidade',NEW.entidade,'registro_id',NEW.registro_id,'campo',NEW.campo,
                      'valor_anterior',NEW.valor_anterior,'valor_novo',NEW.valor_novo,'motivo',NEW.motivo,
                      'solicitado_por',NEW.solicitado_por));
END;

-- Permissões específicas por funcionário
CREATE TRIGGER tr_aud_func_permissoes_ins AFTER INSERT ON funcionario_permissoes
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'funcionario_permissoes', NEW.funcionario_id, 'ALTERAR',
          json_object('permissao',NEW.permissao,'concedida',NEW.concedida));
END;
CREATE TRIGGER tr_aud_func_permissoes_upd AFTER UPDATE ON funcionario_permissoes
WHEN NEW.concedida IS NOT OLD.concedida
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'funcionario_permissoes', NEW.funcionario_id, 'ALTERAR',
          json_object('permissao',OLD.permissao,'concedida',OLD.concedida),
          json_object('permissao',NEW.permissao,'concedida',NEW.concedida));
END;

-- Funcionários (CPF e telefone não são copiados para a auditoria)
CREATE TRIGGER tr_aud_funcionarios_ins AFTER INSERT ON funcionarios
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.fazenda_id, NEW.criado_por, 'funcionarios', NEW.id, 'CRIAR',
          json_object('nome',NEW.nome,'funcao',NEW.funcao,'tipo_vinculo',NEW.tipo_vinculo,
                      'acesso_sistema',NEW.acesso_sistema,'email',NEW.email,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_funcionarios_upd AFTER UPDATE ON funcionarios
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.fazenda_id, NEW.atualizado_por, 'funcionarios', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR' WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR' ELSE 'ALTERAR' END,
          json_object('nome',OLD.nome,'funcao',OLD.funcao,'tipo_vinculo',OLD.tipo_vinculo,'acesso_sistema',OLD.acesso_sistema,
                      'email',OLD.email,'usuario_id',OLD.usuario_id,'data_encerramento',OLD.data_encerramento,
                      'ativo',OLD.ativo,'motivo_inativacao',OLD.motivo_inativacao),
          json_object('nome',NEW.nome,'funcao',NEW.funcao,'tipo_vinculo',NEW.tipo_vinculo,'acesso_sistema',NEW.acesso_sistema,
                      'email',NEW.email,'usuario_id',NEW.usuario_id,'data_encerramento',NEW.data_encerramento,
                      'ativo',NEW.ativo,'motivo_inativacao',NEW.motivo_inativacao,
                      'cpf_alterado', json(CASE WHEN NEW.cpf IS NOT OLD.cpf THEN 'true' ELSE 'false' END),
                      'telefone_alterado', json(CASE WHEN NEW.telefone IS NOT OLD.telefone THEN 'true' ELSE 'false' END)));
END;

-- Notificações: só o texto e a resolução mudam; a identidade é fixa e a
-- pendência resolvida não reabre (uma nova é criada se a situação voltar).
CREATE TRIGGER tr_notificacoes_identidade BEFORE UPDATE ON notificacoes
WHEN NEW.id IS NOT OLD.id OR NEW.fazenda_id IS NOT OLD.fazenda_id OR NEW.chave IS NOT OLD.chave
  OR NEW.tipo IS NOT OLD.tipo OR NEW.natureza IS NOT OLD.natureza OR NEW.criada_em IS NOT OLD.criada_em
  OR OLD.resolvida_em IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Notificação resolvida ou identidade da notificação é imutável'); END;
CREATE TRIGGER tr_notificacoes_leituras_imutavel BEFORE UPDATE ON notificacoes_leituras
BEGIN SELECT RAISE(ABORT, 'Leitura de notificação é imutável'); END;

-- Fazendas
CREATE TRIGGER tr_aud_fazendas_ins AFTER INSERT ON fazendas
BEGIN
  INSERT INTO auditoria (fazenda_id, entidade, registro_id, acao, dados_novos)
  VALUES (NEW.id, 'fazendas', NEW.id, 'CRIAR', json_object('nome',NEW.nome,'ativo',NEW.ativo));
END;
CREATE TRIGGER tr_aud_fazendas_upd AFTER UPDATE ON fazendas
BEGIN
  INSERT INTO auditoria (fazenda_id, usuario_id, entidade, registro_id, acao, dados_anteriores, dados_novos)
  VALUES (NEW.id, NEW.atualizado_por, 'fazendas', NEW.id,
          CASE WHEN OLD.ativo = 1 AND NEW.ativo = 0 THEN 'INATIVAR' WHEN OLD.ativo = 0 AND NEW.ativo = 1 THEN 'REATIVAR' ELSE 'ALTERAR' END,
          json_object('nome',OLD.nome,'ativo',OLD.ativo), json_object('nome',NEW.nome,'ativo',NEW.ativo));
END;

INSERT INTO schema_versao (versao, descricao) VALUES (5, 'Modelagem relacional V4 (Etapa 1, revisada nas Etapas 2 e 3)');
