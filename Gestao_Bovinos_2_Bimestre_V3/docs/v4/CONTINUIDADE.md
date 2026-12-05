# Continuidade do desenvolvimento — Gestão de Bovinos V4

Última atualização: **03/12/2026**, após os ajustes finais da Etapa 3.

## Onde paramos

- **Etapa 3:** concluída, com os ajustes finais aplicados. Relatório em `docs/v4/ETAPA3_RELATORIO_FINAL.md`.
- **Próxima etapa:** Etapa 4 (hospedagem e publicação), que **aguarda autorização** do responsável. Nada da Etapa 4 foi iniciado.
- **Restrições ainda em vigor** até autorização expressa:
  - não fazer commit, push, publicação externa nem contratação de serviços;
  - não executar a migração definitiva da V3;
  - não alterar a documentação acadêmica (Overleaf);
  - não apagar o backup da V3 (`C:\Users\usuario\Downloads\Backups_Gestao_Bovinos\V3_antes_da_V4_20261202_152842\`, 32 arquivos, conferido em 03/12).

## Ajustes finais de 03/12/2026

| Ajuste | Arquivo | Teste |
|---|---|---|
| Mensagem corrigida: "Já existe uma vacina **ativa** com este nome" (também na edição e na reativação) | `backend/v4/gestao/servicos/sanidade.py` | `test_etapa3.TestMensagensCadastrosSanitarios` (1 teste) |
| Teste automatizado das permissões dos funcionários migrados da V3: concessões explícitas, efetivas e revogáveis pelo gerente | `backend/v4/testes/test_migracao_v3_v4.py` | `TestPermissoesMigradas` (2 testes) |
| Relatórios da banca atualizados e empacotados | `docs/v4/banca/`, `Documentacao_Tecnica_Banca_V4.zip` | — |

## Estado verificado em 03/12/2026

| Verificação | Resultado |
|---|---|
| Testes do backend | **108 OK** (`Ran 108 tests in 94.813s`) |
| TypeScript / lint / build | sem erros / sem avisos / gerado (o frontend não mudou nos ajustes) |
| E2E (`npm run e2e`) | 52/52 (execução de 03/12, anterior aos ajustes, que não afetam o frontend) |
| Simulação de implantação | 15/15 |
| Docker | **ausente nesta máquina**: imagem não construída |
| Processos de teste remanescentes | nenhum |
| Repositório Git | branch `main`, sem commits; tudo não rastreado |

## Pacote da documentação técnica

- **Arquivo:** `C:\Users\usuario\Downloads\Gestao_Bovinos_2_Bimestre_V3\docs\v4\Documentacao_Tecnica_Banca_V4.zip`.
- **Conteúdo:** os 11 arquivos `.md` de `docs/v4/banca/` (`README.md` e os documentos 01 a 10).

Se o código mudar:

1. Regenere os documentos 03, 04 e 07 com `python scripts/extrair_documentacao.py`.
2. Refaça o ZIP.

## Ordem recomendada para retomar (Etapa 4, após autorização)

1. Escolher a hospedagem, com Docker e volume persistente.
2. `docker compose up -d --build` no ambiente com Docker. Conferir o health check, a persistência após recriar o contêiner e o backup/restauração (`ETAPA3_RELATORIO_FINAL.md` §6).
3. Configurar o domínio, o proxy HTTPS, `PUBLIC_URL` e `GB_CONFIAR_PROXY=1`.
4. Configurar o SMTP e testar um convite real.
5. Decidir sobre a migração definitiva da V3 ou começar com banco vazio.
6. Fazer o primeiro commit e a publicação (com autorização).

## Como reproduzir a validação

```bash
python -m unittest discover -s backend/v4/testes
cd frontend && npx tsc -b && npm run lint && npm run build && npm run e2e && cd ..
python scripts/validar_implantacao.py
python scripts/extrair_documentacao.py
```

Os testes E2E e as evidências ficam em `frontend/e2e/`:

- `evidencias/2026-12-02_validacao_etapa3/`;
- `evidencias/2026-12-03_validacao_final/`;
- `evidencias/2026-12-03_ajustes_finais/`.
