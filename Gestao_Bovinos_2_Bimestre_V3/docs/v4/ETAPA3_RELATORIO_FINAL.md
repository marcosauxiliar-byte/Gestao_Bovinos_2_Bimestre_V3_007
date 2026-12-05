# Gestão de Bovinos V4 — Etapa 3: relatório de encerramento

**Data:** 03/12/2026. **Versão:** `4.0.0-etapa3`.

**Escopo:** integração, frontend e funcionalidades complementares. Não houve commit, push, publicação nem contratação de serviços. A documentação acadêmica (Overleaf) não foi alterada.

## 1. Resumo executivo

A Etapa 3 está **concluída no que depende do ambiente local**.

- **Frontend React:** reescrito em módulos, com a identidade visual definida (#244F39, #4D895B, #EDF3EC).
- **Integração:** o frontend usa a API V4, com permissões individuais por funcionário, funcionários com ou sem acesso, central de notificações, painel com dados reais, ficha individual do bovino, Movimentação de Pastos, vacinação e manejo.
- **Validação final (03/12/2026):**
  - 108 testes de backend aprovados (105 + 3 criados nos ajustes finais);
  - TypeScript sem erros, lint sem avisos e build de produção gerado;
  - 52/52 passos E2E no navegador real, sem exceções de JavaScript;
  - 15/15 verificações da simulação de implantação.
- **Limitação principal:** o **Docker não está instalado** nesta máquina. O `Dockerfile` e o `docker-compose.yml` estão prontos e revisados, mas **não foram construídos nem executados**. Esse teste fica para o ambiente da Etapa 4.

## 2. Funcionalidades implementadas

| Funcionalidade | Situação | Onde |
|---|---|---|
| Cadastro do proprietário, login e logout, troca de senha, convite por código ou link | Concluída | `Acesso.tsx`, `Configuracoes.tsx`, `servicos/autenticacao.py` |
| Funcionários com acesso opcional (sem e-mail e sem convite quando não há acesso) | Concluída | `Funcionarios.tsx`, `servicos/equipe.py` |
| Permissões individuais por funcionário; venda e morte separadas; **nenhuma permissão operacional automática** | Concluída | Padrão do funcionário: só `atividades.concluir` e `notificacoes.consultar` |
| Central de notificações (prioridades, leitura, resolução automática, sino) respeitando permissões | Concluída | `Notificacoes.tsx`, `servicos/notificacoes.py` |
| Frontend modular com rotas protegidas por permissão, carregamento sob demanda, *error boundary*, responsivo | Concluída | `frontend/src/` |
| Painel de controle com dados reais (indicadores filtráveis, ocupação, vacinação, equipe) | Concluída | `Painel.tsx`, `/painel/indicadores` |
| Ficha individual do bovino (movimentações, vacinações, manejos, ocorrências; venda, morte, inativação, retificação) | Concluída | `FichaBovino.tsx` |
| Movimentação de Pastos: primeira alocação, transferência individual e coletiva atômica, estorno | Concluída | `Movimentacoes.tsx`, `SeletorBovinos.tsx` |
| Vacinação individual e coletiva, agendamentos, pendentes × vacinados, reforços | Concluída | `Vacinacoes.tsx`, `Cadastros.tsx` |
| Manejo e medicamentos | Concluída | `Manejo.tsx`, `FormManejo.tsx` |
| Atividades: distribuição, conclusão em nome de quem não tem acesso, executor × registrador | Concluída | `Atividades.tsx` |
| Testes E2E preservados no projeto | Concluída | `frontend/e2e/` |
| Dockerfile V4, Compose, `.env.example`, health check | Pronto, **não testado em Docker** | raiz do projeto |
| Documentação técnica para a banca | Concluída | `docs/v4/banca/` (10 documentos) |

## 3. Arquivos criados e modificados na Etapa 3

O repositório ainda não tem nenhum commit, então todos os arquivos aparecem como não rastreados no Git. A lista abaixo foi reconstruída a partir do trabalho feito.

**Backend (modificados):**

- `gestao/servicos/sanidade.py` (ajuste final de 03/12): concordância da mensagem de nome duplicado;

- `backend/v4/schema_tabelas.sql`: padrão do funcionário reduzido a `atividades.concluir` e `notificacoes.consultar`;
- `backend/v4/migrar_v3_para_v4.py`: versão `4.0.3-etapa3`; concede explicitamente aos funcionários migrados as consultas que tinham na V3;
- `gestao/compat_v3.py`: `/api/state` devolve só o que o usuário pode consultar;
- `gestao/repositorios.py` e `gestao/servicos/equipe.py`: o catálogo de permissões informa `padrao`;
- `gestao/__init__.py`: versão `4.0.0-etapa3`.

**Testes do backend:**

- `backend/v4/testes/test_etapa3.py` (novo, 15 testes);
- `backend/v4/testes/test_migracao_v3_v4.py`: nova classe `TestPermissoesMigradas` (2 testes);
- ajustados: `apoio.py`, `test_api_v4.py`, `test_compat_v3.py`.

**Frontend:**

- reescritos ou criados: `index.html`, `src/App.tsx`, `src/index.css`, `src/api/{cliente,tipos}.ts`, `src/estado/Sessao.tsx`, `src/util/formato.ts`, `src/componentes/{ui,Layout,SeletorBovinos,FormManejo}.tsx`, `src/paginas/*.tsx` (14 páginas);
- removidos (versão monolítica antiga): `src/Sistema.tsx`, `src/pages/`, `src/App.css`;
- `package.json`: novo script `e2e`.

**E2E (novos):** `frontend/e2e/{executar,roteiro,cdp}.mjs`, `frontend/e2e/README.md`, `frontend/e2e/evidencias/`.

**Implantação:**

- `Dockerfile` e `.dockerignore`, reescritos para a V4;
- `docker-compose.yml` e `.env.example`, novos;
- `.gitignore`, que passa a ignorar `frontend/e2e/saida/`.

**Scripts (novos):**

- `scripts/validar_implantacao.py`: simulação da imagem;
- `scripts/extrair_documentacao.py`: gera os documentos 03, 04 e 07 da banca a partir do código.

**Documentação (nova):**

- `docs/v4/banca/README.md` e os documentos `01_ARQUITETURA.md` a `10_RELATORIO_TESTES.md`;
- `docs/v4/ETAPA3_RELATORIO_FINAL.md` (este arquivo);
- `docs/v4/CONTINUIDADE.md`.

**Não alterados:** `docs/v4/ETAPA1_*`, `docs/v4/ETAPA2_*`, `backend/server.py` (V3), backup da V3 e documentação acadêmica.

## 4. Quantitativos finais

| Item | Quantidade |
|---|---|
| Tabelas da aplicação | **26**, mais a interna `sqlite_sequence` (27 em `sqlite_master`; ver `04_BANCO_DE_DADOS.md`) |
| Triggers / índices declarados | 122 / 34 |
| Chaves estrangeiras | 87 |
| Permissões | 44, em 12 módulos de catálogo; 4 exclusivas do gerente |
| Módulos Python do backend (`gestao/`) | 25 |
| Classes do backend | 75, com 279 métodos (inclui exceções, validadores e repositórios) |
| Serviços / repositórios | 12 serviços concretos / 20 classes de repositório (incluindo 2 bases) |
| Endpoints | **91**: 83 da API V4 (4 públicos) e 8 de compatibilidade V3 (3 públicos) |
| Arquivos-fonte do frontend | 23 (`.ts`/`.tsx`), com 14 páginas e 4 componentes, além de `index.css` |
| Rotas da SPA | 17, mais a página "não encontrada" |
| Testes automatizados do backend | 108 |
| Passos E2E no navegador | 52 |

## 5. Resultados dos testes (03/12/2026)

| Comando | Resultado real |
|---|---|
| `python -m unittest discover -s backend/v4/testes` | `Ran 105 tests in 101.781s` — **OK**; após os ajustes finais: `Ran 108 tests in 94.813s` — **OK** |
| `npx tsc -b` (frontend) | saída 0, **sem erros** |
| `npm run lint` (oxlint 1.81.0) | saída 0, **nenhum aviso ou erro** |
| `npm run build` | saída 0, build gerado (JS principal 196,66 kB / 61,72 kB gzip) |
| `npm run e2e` | **52/52 passos aprovados**; console com 6 registros de rede, todos de testes negativos propositais; 0 exceções JS |
| `python scripts/validar_implantacao.py` | **15/15** (health check, rotas SPA, persistência, backup, restauração) |
| `docker build` / `docker compose up` | **não executado**: Docker ausente |

**Regressões:** nenhuma. Tudo o que já estava aprovado continua aprovado: os 105 testes anteriores (agora 108) e os 52 passos.

Na execução E2E interrompida em 02/12 houve 2 falhas, causadas pela configuração do novo executor (faltava `GB_NOTIFICACOES_INTERVALO=0`), e não por defeito do sistema. Detalhes em `banca/10_RELATORIO_TESTES.md` §3.3.

## 6. Situação do Docker

| Item | Situação |
|---|---|
| Docker / Docker Desktop / WSL nesta máquina | **Ausentes** (`docker`: comando não reconhecido; WSL não instalado) |
| `Dockerfile` | Pronto: multi-stage `node:22-slim` → `python:3.15-slim`; usuário sem privilégios `gestao` (uid 10001); `HOST=0.0.0.0`, `PORT=8000`, `GB_DB_PATH=/data/dados_v4.sqlite3`, `GB_FRONTEND_DIST`; `VOLUME /data`; `HEALTHCHECK` em `/api/v4/saude` |
| `.dockerignore` | Exclui `.git`, `node_modules`, bancos, `.env`, chaves, backups, testes, `frontend/e2e` e docs |
| `docker-compose.yml` | Volume nomeado `gestao_dados`, `env_file: .env`, porta publicada só em `127.0.0.1:8000`, `read_only` + `tmpfs /tmp`, `no-new-privileges`, `restart: unless-stopped` |
| Compatibilidade de versões | Node 22 (Vite 8 exige 20.19+/22.12+) e Python 3.15: as mesmas linhas usadas nos testes locais |
| Build da imagem | **Não executado** |
| Inicialização do contêiner / health check / persistência após recriação | **Não executados em Docker**; comportamento equivalente validado pela simulação (15/15) |
| Backup e restauração | Validados na simulação, com o mesmo método que será usado no contêiner (API de backup on-line do SQLite) |

### Procedimento de backup (contêiner em execução)

O banco usa o modo WAL, então **não copie o arquivo `.sqlite3` com o servidor rodando**. Use a API de backup on-line:

```bash
# 1. gerar a cópia consistente dentro do volume
docker exec gestao-bovinos python -c "import sqlite3; o=sqlite3.connect('/data/dados_v4.sqlite3'); d=sqlite3.connect('/data/backup.sqlite3'); o.backup(d); d.close(); o.close()"
# 2. verificar a integridade
docker exec gestao-bovinos python -c "import sqlite3; print(sqlite3.connect('/data/backup.sqlite3').execute('PRAGMA integrity_check').fetchone()[0])"
# 3. copiar para fora do contêiner (com data no nome) e guardar fora do servidor
docker cp gestao-bovinos:/data/backup.sqlite3 ./backups/dados_v4_$(date +%Y%m%d_%H%M).sqlite3
```

Com Compose, o nome do contêiner aparece em `docker compose ps`. A recomendação é um backup diário, guardando pelo menos 7 cópias, com uma delas fora do servidor.

### Procedimento de restauração

```bash
docker compose stop gestao-bovinos                       # 1. parar a aplicação
docker run --rm -v gestao-bovinos_gestao_dados:/data -v "$PWD/backups":/b alpine \
  sh -c "cp /data/dados_v4.sqlite3 /data/antes_da_restauracao.sqlite3 2>/dev/null; \
         rm -f /data/dados_v4.sqlite3-wal /data/dados_v4.sqlite3-shm; \
         cp /b/dados_v4_AAAAMMDD_HHMM.sqlite3 /data/dados_v4.sqlite3; chown 10001:10001 /data/dados_v4.sqlite3"
docker compose start gestao-bovinos                      # 2. subir de novo
curl -fsS http://127.0.0.1:8000/api/v4/saude             # 3. conferir e entrar no sistema
```

O nome real do volume aparece em `docker volume ls`; o Compose prefixa com o nome da pasta. Os comandos de backup e restauração **ainda não foram executados em Docker**. A lógica equivalente foi validada por `scripts/validar_implantacao.py`.

### HTTPS

A aplicação não termina TLS. Em produção ela deve ficar atrás de um proxy reverso com HTTPS: o proxy da plataforma de hospedagem, Caddy ou Nginx com certificado Let's Encrypt. O proxy encaminha para `127.0.0.1:8000`. Configure então:

- `PUBLIC_URL=https://<domínio>`, usado nos links de convite;
- `GB_CONFIAR_PROXY=1`, para o limite de login usar o IP real do `X-Forwarded-For`. **Use somente atrás de um proxy confiável.**

Exemplo de Caddyfile (Etapa 4):

```
bovinos.exemplo.com.br {
    reverse_proxy 127.0.0.1:8000
    header Strict-Transport-Security "max-age=31536000"
}
```

## 7. Segurança e permissões

- **Senhas:** PBKDF2-HMAC-SHA256 com 600 mil iterações e sal individual.
- **Tokens:** sessão e convite são aleatórios e guardados **só como hash SHA-256**. A sessão expira em 24 h e é revogada no logout, na troca de senha, na revogação de acesso e na inativação.
- **Login:** limite de tentativas (5 por e-mail / 30 por IP em 15 min, com HTTP 429). A mensagem é a mesma para e-mail inexistente e para senha errada.
- **Autorização:** sempre no backend (403), em todas as rotas. O frontend só esconde menus e botões.
  - Padrão do funcionário: apenas `atividades.concluir` e `notificacoes.consultar`.
  - O gerente decide cada módulo, inclusive as consultas.
  - Venda e morte são permissões separadas.
  - As permissões exclusivas (`equipe.gerenciar`, `fazenda.gerenciar`, `auditoria.consultar`, `bovinos.retificar`) não podem ser delegadas; o servidor e o banco recusam.
- **Isolamento entre fazendas:**
  - serviços sempre filtram por `fazenda_id`;
  - FKs compostas `(fazenda_id, id)` no banco;
  - registro de outra fazenda responde 404, sem revelar que existe.
- **Integridade:**
  - nenhuma exclusão física (DELETE → 405, triggers bloqueiam);
  - histórico, auditoria e retificações são imutáveis;
  - as regras de negócio são repetidas em 122 triggers.
- **HTTP:**
  - corpo limitado a 64 KB e só em JSON;
  - *query strings* e campos não declarados são recusados;
  - cabeçalhos `nosniff`, `X-Frame-Options: DENY`, `no-referrer` e `no-store`;
  - erros internos não expõem detalhes.
- **Credenciais:**
  - nenhuma credencial está no código ou na imagem;
  - SMTP só por variáveis de ambiente (`.env` fora do Git e da imagem);
  - a senha do E2E é aleatória por execução.
- **Contêiner:** usuário sem privilégios, sistema de arquivos somente leitura (Compose) e porta publicada só em localhost.

## 8. Pendências e limitações conhecidas

1. **Docker não validado:** construir a imagem e executar o contêiner, o health check, a persistência após recriação e o backup/restauração **no ambiente com Docker** (Etapa 4).
2. **SMTP real não testado:** configurar um provedor e enviar um convite real. Sem SMTP, o convite é entregue manualmente pelo gerente: código e link na tela.
3. **Migração definitiva V3 → V4 não executada:** aguarda autorização. Foi testada só em cópias.
4. ~~Permissões migradas sem teste automatizado~~ — **resolvido em 03/12**: `TestPermissoesMigradas` (2 testes).
5. ~~Texto com erro de concordância~~ — **corrigido em 03/12**: "Já existe uma vacina ativa com este nome" (`servicos/sanidade.py`), coberto por teste.
6. **Cobertura de navegadores e aparelhos:** testados só Edge/Chromium e larguras emuladas (390/820 px).
7. **Escala:** SQLite com um processo atende propriedades pequenas e médias. Não houve teste de carga.
8. **Frontend V3 legado:** o backend V3 (`backend/server.py`) continua no repositório como referência, sem uso na imagem. Removê-lo é decisão posterior. *(Atualização de 04/12/2026: movido para `backend/legado_v3/server.py`.)*
9. **Controle de versão:** o repositório Git ainda não tem commits; o primeiro commit aguarda autorização.

## 9. Recomendações para publicação (Etapa 4)

1. Escolher uma hospedagem com Docker e **volume persistente**. Exemplos: uma VPS com Docker Compose, ou uma plataforma de contêiner com disco persistente. Discos efêmeros não servem para SQLite.
2. Construir e testar a imagem nesse ambiente:
   - `docker compose up -d --build`;
   - `curl /api/v4/saude`;
   - repetir `scripts/validar_implantacao.py` adaptado, ou os passos da §6.
3. Configurar o HTTPS no proxy, `PUBLIC_URL` e `GB_CONFIAR_PROXY=1`.
4. Configurar o SMTP (porta 465/SSL) e testar um convite real.
5. Agendar backup diário (§6) e testar uma restauração antes de cadastrar dados reais.
6. Decidir sobre a migração definitiva da V3 (com backup e SHA-256, conforme a Etapa 1) ou começar com banco vazio.
7. Fazer o primeiro commit e, se desejado, publicar o repositório, ambos mediante autorização.

## 10. Execução local

```bash
# backend (Python 3.10+; testado em 3.15)
python backend/v4/servidor.py                 # http://127.0.0.1:8000 — banco: dados_v4.sqlite3 na raiz

# frontend em desenvolvimento (outra janela)
cd frontend && npm ci && npm run dev          # http://localhost:5173 (proxy /api → 8000)

# ou frontend compilado servido pelo backend
cd frontend && npm run build && cd .. && python backend/v4/servidor.py

# testes
python -m unittest discover -s backend/v4/testes
cd frontend && npx tsc -b && npm run lint && npm run build && npm run e2e
python scripts/validar_implantacao.py
python scripts/extrair_documentacao.py         # regenera docs/v4/banca/03, 04 e 07
```

Variáveis de ambiente: ver `.env.example`. As principais são:

- `GB_DB_PATH`, `HOST`, `PORT`, `PUBLIC_URL`, `GB_CONFIAR_PROXY`;
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`;
- ajustes opcionais: `GB_SESSAO_HORAS`, `GB_CONVITE_HORAS`, `GB_PBKDF2_ITERACOES`, `GB_LOGIN_*`, `GB_NOTIFICACOES_INTERVALO`, `GB_TAMANHO_MAXIMO_CORPO`, `GB_FRONTEND_DIST`.

O primeiro acesso a um banco vazio é feito pela tela "Sou gerente e quero cadastrar minha propriedade".

## 11. Parecer técnico

A Etapa 3 atende aos requisitos funcionais definidos.

- **Validação:** testes automatizados (108), testes reais no navegador (52 passos, com os papéis de gerente e de funcionário, isolamento entre fazendas, responsividade e persistência) e simulação da implantação (15 verificações).
- **Regras obrigatórias garantidas em três camadas:**
  - interface: sem pasto no cadastro do bovino; primeira alocação só por Movimentação de Pastos;
  - serviços: sem exclusão definitiva; funcionário sem conta; permissões controladas pelo gerente sem concessão automática;
  - banco: venda e morte separadas, histórico preservado, painel com dados reais, notificações por permissão, isolamento entre fazendas.

**Pendência objetiva para considerar a implantação pronta:** a validação do contêiner em um ambiente com Docker, que esta máquina não tem. Ela deve ser o primeiro passo da Etapa 4.

**Parecer:** Etapa 3 concluída, com a ressalva da validação Docker. O sistema está pronto para a apresentação à banca e para iniciar a Etapa 4 (hospedagem e publicação), que aguarda autorização.
