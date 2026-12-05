# 02 — Tecnologias e versões efetivas

As versões foram conferidas em 03/12/2026, nesta máquina de desenvolvimento:

- Node, Vite, TypeScript e oxlint: comandos `--version`;
- bibliotecas React: `node_modules/*/package.json`;
- Python e SQLite: `sys.version` e `sqlite3.sqlite_version`.

## Backend

| Tecnologia | Versão efetiva | Finalidade |
|---|---|---|
| Python (CPython) | **3.15.2** | Linguagem do backend. Só a **biblioteca padrão** é usada; não há `requirements.txt` nem pacotes de terceiros |
| `http.server` (`ThreadingHTTPServer`) | stdlib 3.15 | Servidor HTTP multithread da API e dos arquivos do frontend |
| `sqlite3` / SQLite | módulo stdlib / biblioteca **3.53.4** | Banco relacional embarcado: tabelas `STRICT`, chaves estrangeiras, triggers, modo WAL |
| `hashlib` (PBKDF2-HMAC-SHA256), `secrets`, `hmac` | stdlib | Hash de senhas (600 mil iterações), tokens e códigos de convite aleatórios, comparação em tempo constante |
| `smtplib` + `ssl` | stdlib | Envio de convites por e-mail (SMTP com SSL, porta 465) |
| `unittest` | stdlib | 108 testes automatizados do backend |
| `ast` | stdlib | Extração automática da documentação de classes (`scripts/extrair_documentacao.py`) |

**Requisito mínimo:** as anotações `str | None` exigem Python **3.10 ou superior**, e as tabelas `STRICT` exigem SQLite **3.37 ou superior**. Os testes foram executados em 3.15.2 com SQLite 3.53.4.

## Frontend

| Tecnologia | Versão efetiva | Finalidade |
|---|---|---|
| Node.js | **22.23.1** | Ambiente de build e de testes E2E (o `WebSocket` global do Node 22 é usado pelo cliente CDP) |
| npm | (acompanha o Node) | Gerenciador de pacotes (`package-lock.json` versionado) |
| React / React DOM | **19.2.8** | Biblioteca de interface (componentes funcionais, *hooks*, `lazy`/`Suspense`) |
| React Router DOM | **7.18.3** | Rotas da SPA e guarda de permissão por rota |
| TypeScript | **6.0.3** | Tipagem estática (`tsc -b`, sem erros) |
| Vite | **8.2.2** | Servidor de desenvolvimento e build de produção (divisão de código por página) |
| @vitejs/plugin-react | ^6.1.0 | Integração React no Vite |
| oxlint | **1.81.0** | Análise estática (lint) do código |
| CSS próprio | — | Identidade visual (`#244F39`, `#4D895B`, `#EDF3EC`) e layout responsivo, sem framework de CSS |

O `vite.config.ts` usa um *proxy* de desenvolvimento para `/api`. Em produção, o backend serve o `frontend/dist` na mesma origem.

## Testes e qualidade

| Ferramenta | Versão | Finalidade |
|---|---|---|
| unittest (Python) | stdlib 3.15 | Testes de regras, API, migração, compatibilidade e Etapa 3 (108 testes) |
| Microsoft Edge (headless) + Chrome DevTools Protocol | instalado no Windows | Testes E2E no navegador real (`frontend/e2e/`, 52 passos), sem Playwright/Selenium |
| `scripts/validar_implantacao.py` | — | Simulação da imagem Docker (health check, SPA, persistência, backup/restauração) |

## Implantação

| Tecnologia | Versão | Finalidade | Situação |
|---|---|---|---|
| Docker (multi-stage) | imagem `node:22-slim` → `python:3.15-slim` | Empacotar frontend compilado + backend em uma imagem | **Dockerfile pronto; não construído**: Docker não está instalado nesta máquina |
| Docker Compose | especificação Compose | Volume nomeado `gestao_dados`, `.env`, porta 8000 local, contêiner somente leitura | Pronto, não executado |
| Proxy reverso HTTPS (Caddy, Nginx ou o da hospedagem) | a definir na Etapa 4 | TLS/HTTPS e encaminhamento para a porta 8000 | Documentado |

### Compatibilidade das versões escolhidas para a imagem

| Item | Imagem | Desenvolvimento | Compatível? |
|---|---|---|---|
| Node.js | `node:22-slim` | 22.23.1 | Sim, mesma linha 22. O Vite 8 exige Node 20.19+ ou 22.12+ |
| Python | `python:3.15-slim` | 3.15.2 | Sim, mesma linha 3.15 |
| SQLite na imagem Python | biblioteca do Debian da imagem | 3.53.4 | Requer 3.37 ou superior (`STRICT`); as imagens Debian atuais atendem. **Não verificado** sem Docker |
