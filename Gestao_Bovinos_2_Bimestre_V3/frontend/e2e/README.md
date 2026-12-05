# Testes E2E no navegador (Gestão de Bovinos V4)

O roteiro percorre o sistema real em **52 passos**, de ponta a ponta:

- **Ambiente:** Microsoft Edge (ou Chrome) em modo headless, contra o backend V4, que serve o build de produção.
- **Banco:** temporário, criado e apagado a cada execução. **Nunca** o banco de produção.
- **Dependências:** nenhuma além do Node 22+ (WebSocket global) e de um navegador Chromium instalado.

## Como executar

```bash
cd frontend
npm run build        # o backend serve frontend/dist
npm run e2e          # = node e2e/executar.mjs
```

O executor (`executar.mjs`):

1. Cria um banco temporário e inicia `python backend/v4/servidor.py` na porta 8077, com `GB_PBKDF2_ITERACOES=100000`, `GB_NOTIFICACOES_INTERVALO=0` e sem SMTP.
2. Espera `/api/v4/saude` responder.
3. Roda `roteiro.mjs`.
4. Encerra o servidor e apaga o banco.

O código de saída é 0 quando os 52 passos passam.

### Variáveis opcionais

| Variável | Padrão | Uso |
|---|---|---|
| `E2E_PORTA` | 8077 | Porta do backend de testes |
| `E2E_PYTHON` | `python` | Interpretador Python |
| `E2E_NAVEGADOR` | Edge/Chrome nos caminhos padrão | Caminho do executável do navegador |
| `E2E_TELAS` | `e2e/saida/telas` | Pasta das capturas de tela |

## Saída

Em `frontend/e2e/saida/` (fora do Git):

- `resultado.txt`: passos OK/FALHA, erros de console e respostas HTTP ≥ 400;
- `servidor.log`: log do backend de testes;
- `telas/`: capturas de tela, mais `falha-N.png` quando um passo falha.

As evidências oficiais ficam em `evidencias/<data>_<descrição>/`. Execução final: `evidencias/2026-12-03_validacao_final/` (52/52).

## Credenciais

- **Senha:** gerada aleatoriamente a cada execução (`e2e-` + 12 caracteres).
- **E-mails:** fictícios e únicos por rodada (`*.fazenda-e2e.test`).
- **Credenciais reais:** nenhuma está gravada nos arquivos.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `executar.mjs` | Sobe o backend com banco temporário e roda o roteiro |
| `roteiro.mjs` | Os 52 passos, cada um com verificações na tela e, quando preciso, na API |
| `cdp.mjs` | Cliente mínimo do Chrome DevTools Protocol, com ajudantes para preencher, clicar e aguardar |
