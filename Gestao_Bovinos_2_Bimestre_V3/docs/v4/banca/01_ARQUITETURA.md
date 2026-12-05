# 01 — Arquitetura do sistema

Gestão de Bovinos **V4** (versão `4.0.0-etapa3`). Este documento descreve a arquitetura **como está no código** em 03/12/2026.

## 1. Visão geral

Aplicação web cliente-servidor de **página única (SPA)**, com um único processo servidor:

```
 Navegador (React SPA)                         Servidor Python (um processo)                 Arquivo SQLite
┌──────────────────────────┐  HTTP/JSON  ┌──────────────────────────────────────────┐   ┌───────────────────┐
│ páginas / componentes    │ ──────────► │ servidor_http  (HTTP, limites, cabeçalhos)│   │ 26 tabelas        │
│ estado da sessão         │  /api/v4/*  │ aplicacao      (rotas, autenticação, erros)│   │ 122 triggers      │
│ cliente da API (fetch)   │ ◄────────── │ controladores  (API REST)  compat_v3       │──►│ 34 índices        │
│                          │  token      │ servicos       (regras de negócio)         │SQL│ (dados_v4.sqlite3)│
│                          │  Bearer     │ repositorios   (SQL)                        │   └───────────────────┘
└──────────────────────────┘             │ banco          (conexão, schema, transações)│
         ▲  arquivos estáticos (/, /bovinos, ...)  └──────────────────────────────────────────┘
         └──────────── o mesmo servidor entrega frontend/dist (index.html + assets)
```

- **Mesma origem**: o backend serve a API (`/api/...`) e o frontend compilado (`frontend/dist`). Não há CORS nem servidor web separado.
- **Sem dependências externas no backend**: só a biblioteca padrão do Python (`http.server`, `sqlite3`, `hashlib`, `smtplib`...).
- **Multi-propriedade (multi-tenant)**: cada fazenda é isolada pela coluna `fazenda_id`, conferida nos serviços **e** nas chaves estrangeiras compostas do banco.

## 2. Backend — camadas (`backend/v4/gestao/`)

| Camada | Arquivo(s) | Responsabilidade |
|---|---|---|
| Entrada | `servidor.py` | Lê a configuração do ambiente, cria a `Aplicacao` e o servidor HTTP |
| HTTP | `servidor_http.py` | `ThreadingHTTPServer`; separa `/api/*` (JSON) de arquivos estáticos; fallback da SPA para `index.html`; limite de corpo (64 KB), JSON obrigatório, `Content-Length` obrigatório, tempo limite de 30 s; cabeçalhos `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` |
| Aplicação | `aplicacao.py`, `rotas.py` | Composição de todos os serviços; `Roteador` (método + caminho com `{id}`); autenticação do token; conversão de exceções em respostas JSON (`{"error": "..."}`) sem expor detalhes internos |
| Controladores | `controladores.py` (API V4, 83 rotas) e `compat_v3.py` (8 rotas da API antiga) | Validam a *query string* com campos declarados, chamam o serviço e escolhem o status (200/201) |
| Serviços | `servicos/*.py` (12 classes de serviço) | Regras de negócio, permissões (`ctx.exigir`), fazenda ativa, transações, histórico e notificações |
| Repositórios | `repositorios.py` (19 classes, incluindo as bases `Repositorio` e `RepositorioCadastro`) + `RepositorioNotificacoes` | Todo o SQL parametrizado; sempre filtrado por `fazenda_id` |
| Modelos e validação | `modelos.py`, `validacao.py`, `erros.py` | `Contexto` do usuário, vocabulários (sexo, condição...), `Esquema`/`Campo` para validar o JSON, hierarquia de exceções com status HTTP |
| Banco | `banco.py`, `schema_tabelas.sql`, `schema_regras.sql` | Conexão por *thread*, `PRAGMA foreign_keys=ON`, WAL, `busy_timeout`; cria o schema na primeira execução; recusa banco da V3 ou de versão desconhecida |
| Apoio | `seguranca.py`, `email.py`, `tempo.py`, `config.py` | PBKDF2-SHA256 (600 mil iterações), tokens aleatórios guardados só como hash SHA-256, envio SMTP, data de Brasília, variáveis de ambiente |

### Fluxo de uma requisição

1. `servidor_http` lê e valida o corpo e monta uma `Requisicao` (método, caminho, *query*, corpo, token, IP).
2. `Aplicacao.processar` resolve a `Rota`. Se a rota é autenticada, `ServicoAutenticacao.autenticar` transforma o token em `Contexto`: usuário, fazenda e **conjunto efetivo de permissões**.
3. O controlador valida a *query* e chama o serviço.
4. O serviço:
   - confere as permissões (`ctx.exigir` / `exigir_algum`) e a fazenda ativa;
   - valida o corpo com um `Esquema`;
   - abre uma transação (`with banco.transacao()`) e usa os repositórios.
5. Os triggers do banco aplicam as regras de integridade como **segunda barreira**. Exemplos: exclusão proibida, capacidade do pasto, imutabilidade de histórico.
6. As exceções viram status HTTP:
   - **400** validação;
   - **401** sessão;
   - **403** permissão;
   - **404** não encontrado;
   - **405** método ou DELETE;
   - **409** regra de negócio;
   - **413** corpo grande;
   - **415** sem JSON;
   - **429** excesso de tentativas de login;
   - **502** SMTP;
   - **503** banco ocupado.

### Permissões

- **Permissões efetivas:**
  - gerente: todas as 44 permissões;
  - funcionário: padrão do perfil (`perfil_permissoes`) + concessões ou revogações individuais (`funcionario_permissoes`).
- **Padrão do funcionário:** apenas `atividades.concluir` e `notificacoes.consultar`. Nenhum módulo operacional é liberado sem decisão do gerente.
- **Exclusivas do gerente** (não delegáveis): `equipe.gerenciar`, `fazenda.gerenciar`, `auditoria.consultar` e `bovinos.retificar`.
- **Verificação em dois níveis:**
  - no frontend, esconde menus e botões;
  - no backend, recusa com 403 sempre, mesmo em chamada direta.

## 3. Frontend — camadas (`frontend/src/`)

| Camada | Arquivo(s) | Responsabilidade |
|---|---|---|
| Entrada | `main.tsx`, `App.tsx` | `BrowserRouter`, `ProvedorSessao`, rotas com carregamento sob demanda (`lazy` + `Suspense`), guarda de rota `Exige` (permissão), `LimiteErro` (*error boundary*), páginas "Acesso não autorizado" e "Página não encontrada" |
| Estado | `estado/Sessao.tsx` | Contexto React com sessão, `pode()`, `podeAlguma()`, `entrar`, `sair`, `recarregar`; revalida a sessão ao voltar para a aba; reage ao evento de sessão encerrada (401) |
| Cliente da API | `api/cliente.ts`, `api/tipos.ts` | `fetch` para `/api/v4` com `Authorization: Bearer`; token em `sessionStorage` (`gb_token`); erro padronizado `ErroApi`; tipos TypeScript de todas as respostas |
| Componentes | `componentes/ui.tsx` | Biblioteca própria: `Formulario`, `Campo`, `Dialogo` (`<dialog>` nativo), `DialogoMotivo`, `Tabela` (vira cartões no celular), `Paginacao`, `Abas`, `CartaoIndicador`, `BarraOcupacao`, `Mensagens`, `useDados`, `useAcao` |
| Componentes de domínio | `Layout.tsx`, `SeletorBovinos.tsx`, `FormManejo.tsx` | Menu lateral filtrado por permissão e sino de notificações (consulta a cada 60 s); pesquisa paginada com seleção múltipla de bovinos; formulário de manejo |
| Páginas | `paginas/*.tsx` (14 arquivos) | Acesso, Painel, Bovinos (+ Novo), FichaBovino, Pastos, Movimentacoes, Cadastros (Tipos de vacina, Medicamentos), Vacinacoes, Manejo, Historico, Funcionarios (+ Novo, Detalhe), Atividades, Notificacoes, Configuracoes |
| Utilitários | `util/formato.ts` | Data de hoje no fuso de Brasília, formatação pt-BR, rótulos e vocabulários |
| Estilo | `index.css` | Identidade visual `#244F39`, `#4D895B`, `#EDF3EC`; responsivo (1100/900/650 px) |

### Rotas da SPA e permissão exigida

| Rota | Tela | Exige |
|---|---|---|
| `/` | Painel de controle (ou primeiro módulo autorizado) | `painel.consultar` |
| `/bovinos`, `/bovinos/:id` | Pesquisa / ficha do bovino | `bovinos.consultar` |
| `/bovinos/novo` | Novo bovino | `bovinos.cadastrar` |
| `/manejo` | Manejo | `manejos.consultar` ou `manejos.registrar` |
| `/vacinacoes` | Vacinações | `vacinacoes.consultar`, `.agendar` ou `.aplicar` |
| `/tipos-vacina` | Tipos de vacina | `vacinas.consultar` |
| `/medicamentos` | Medicamentos | `medicamentos.consultar` |
| `/pastos` | Pastos | `pastos.consultar` |
| `/movimentacoes` | Movimentação de pastos | `movimentacoes.consultar` ou `.registrar` |
| `/historico` | Histórico | `historico.consultar` |
| `/funcionarios`, `/funcionarios/novo`, `/funcionarios/:id` | Equipe | somente gerente |
| `/atividades` | Atividades | `atividades.consultar`, `.concluir` ou `.cadastrar` |
| `/notificacoes` | Central de notificações | `notificacoes.consultar` |
| `/configuracoes` | Conta e propriedade | qualquer usuário autenticado |

## 4. Comunicação HTTP/JSON

- **Prefixo:** `/api/v4`. O corpo é sempre JSON (`Content-Type: application/json`, até 64 KB).
- **Autenticação:**
  - `POST /api/v4/auth/login` devolve `{token, expira_em, ...}`;
  - as chamadas seguintes enviam `Authorization: Bearer <token>`;
  - o servidor guarda só o hash SHA-256 do token. A sessão dura 24 h e pode ser revogada.
- **Respostas:**
  - **listas:** `{"itens": [...], "total": n}`, e a pesquisa de bovinos é paginada (`pagina`, `por_pagina`, `total`);
  - **criação:** HTTP 201;
  - **erros:** `{"error": "mensagem em português"}`.
- **Exclusão:** qualquer `DELETE` responde **405** com "Exclusão definitiva não é permitida. Utilize a inativação, o cancelamento ou a anulação."
- **Sessão encerrada no servidor** (401): o frontend dispara o evento `gb:sessao-encerrada` e volta ao login com aviso.
- **Atualização do sino:** quando uma ação altera notificações, o evento `gb:notificacoes-alteradas` atualiza o contador.

## 5. Implantação

O contêiner é descrito no `Dockerfile`:

1. Estágio `node:22-slim`: compila o frontend.
2. Estágio `python:3.15-slim`: roda `backend/v4/servidor.py` com o usuário sem privilégios `gestao`.

Configuração:

- **Volume:** `/data`, com o banco em `GB_DB_PATH=/data/dados_v4.sqlite3`.
- **Health check:** `GET /api/v4/saude`.
- **HTTPS:** fica com o proxy reverso da hospedagem (ver `ETAPA3_RELATORIO_FINAL.md`).
