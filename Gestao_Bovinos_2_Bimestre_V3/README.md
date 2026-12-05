# Gestão de Bovinos — Sistema para Controle e Acompanhamento do Histórico Individual de Bovinos

Projeto da disciplina Fábrica de Software I (UEG — Unidade Goianésia, Sistemas para Internet, 2026/2).
Autores: Maria Eduarda de Oliveira Martins e Marcos Antônio dos Santos de Lima. Professor: Vanderlei Sousa da Silva.

- **Backend:** Python 3.11+ orientado a objetos, API REST/JSON em `/api/v4`, banco relacional SQLite (26 tabelas). Sem dependências Python externas.
- **Frontend:** React 19 + TypeScript + Vite, em `frontend/`.
- **Documentação acadêmica (versão 007):** `docs/007/` — PDF, projeto LaTeX (Overleaf) e fontes dos diagramas.

## Abrir no Visual Studio Code (Windows)

1. Extraia o zip e abra a pasta `Gestao_Bovinos_2_Bimestre_V3` com **Arquivo → Abrir Pasta...**.
2. Aceite instalar as extensões recomendadas (Python, Python Debugger e LaTeX Workshop). A lista está em `.vscode/extensions.json`.
3. Pré-requisitos: **Python 3.11 ou mais novo** (comando `python` no terminal) e **Node.js 24** (para o frontend).
4. Use **Terminal → Executar Tarefa...** (`Ctrl+Shift+P` → "Tasks: Run Task"):

| Tarefa | O que faz |
| --- | --- |
| `Sistema: abrir no navegador (backend + build)` | Roda a API e serve o frontend já compilado em http://127.0.0.1:8000 (não precisa de `npm`) |
| `Backend: iniciar API V4` | Só a API, em http://127.0.0.1:8000 |
| `Frontend: modo desenvolvimento (Vite)` | Frontend com recarga automática em http://localhost:5173 (precisa do backend rodando) |
| `Frontend: instalar dependências` | `npm install` na pasta `frontend` |
| `Frontend: compilar (build)` | Verifica o TypeScript e gera `frontend/dist` |
| `Testes: backend (108 testes)` | Executa os testes automatizados do backend |
| `Dados: popular demonstração` | Cria um gerente, pastos, bovinos, vacinas e funcionários fictícios (com o backend rodando) |

Para depurar o backend, use **Executar e Depurar** (`F5`) → "Backend: depurar API V4".

## Executar pelo terminal

```powershell
# 1) Backend (deixe este terminal aberto)
python backend/v4/servidor.py

# 2) Abra http://127.0.0.1:8000  (frontend já compilado em frontend/dist)
#    ou, para desenvolver o frontend, em outro terminal:
cd frontend
npm install
npm run dev        # http://localhost:5173 (encaminha /api para a porta 8000)
```

O banco `dados_v4.sqlite3` é criado vazio na raiz do projeto na primeira execução. O primeiro acesso é o cadastro do gerente e da propriedade pela tela de login. Para usar outro arquivo de banco: `$env:GB_DB_PATH="C:\caminho\banco.sqlite3"` antes de iniciar.

Dados de demonstração (com o backend rodando): `python scripts/popular_dados_demo.py`. Gerente: `gerente@exemplo.com` / `Senha@1234`.

## Testes

```powershell
cd backend/v4
python -m unittest discover -s testes     # 108 testes
```

Os casos de teste funcionais do capítulo 7 do documento 007 (CT-01 a CT-19, executados em 04/12/2026) estão em `docs/007/CASOS_DE_TESTE_007.md`.

## Convites de funcionários

Sem SMTP configurado, o sistema mostra ao gerente o código e o link do convite para entrega manual (MSGS-22). Com SMTP (`SMTP_HOST`, `SMTP_PORT` = 465, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` e `PUBLIC_URL`; veja `.env.example`), o convite é enviado por e-mail (MSGS-23). O código vale 48 horas e é de uso único.

## Publicação

O `Dockerfile` e o `docker-compose.yml` empacotam a aplicação com volume persistente em `/data`. A execução do contêiner e a publicação com HTTPS ainda não foram validadas (RNF-07 em andamento).

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `backend/v4/` | API V4: `servidor.py` (inicia), `gestao/` (camadas de controle, serviços, repositórios e validação), `schema_tabelas.sql` e `schema_regras.sql`, `testes/` |
| `backend/legado_v3/` | Servidor antigo da V3 (gravava tudo em JSON numa tabela). **Não é usado pelo sistema**; fica só como referência para os testes de compatibilidade e a migração V3 → V4 |
| `frontend/` | Interface React; `dist/` é o build servido pelo backend |
| `docs/007/` | Documento acadêmico 007 (PDF), projeto LaTeX e fontes dos diagramas |
| `docs/v4/` | Documentação técnica extraída do código (arquitetura, classes, banco, API, mensagens, testes) |
| `scripts/` | Extração da documentação técnica, validação de implantação e dados de demonstração |
