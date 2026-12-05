# Documento acadêmico 007

Versão do documento entregue à banca, conferida com o código deste repositório em 04/12/2026.

| Arquivo | Conteúdo |
| --- | --- |
| `007.pdf` | Documento compilado (125 páginas), no modelo abnTeX2 do professor |
| `documento_latex/` | Projeto LaTeX (o mesmo do "007 - Projeto Overleaf.zip"); arquivo principal `Monografia.tex` |
| `diagramas_fonte/` | Fontes editáveis dos diagramas: Graphviz (`.dot`) e Mermaid (`.mmd`) |
| `CASOS_DE_TESTE_007.md` | Casos de teste CT-01 a CT-19 do capítulo 7, com o resultado obtido |
| `MENSAGENS_007.md` | Mensagens com os códigos MSGS, MSGC, MSGE e MSGI da seção 5.2 |

## Compilar o documento

- **Overleaf:** compacte o conteúdo de `documento_latex/` (ou use o zip "007 - Projeto Overleaf") e envie como novo projeto.
- **VS Code (LaTeX Workshop):** abra `documento_latex/Monografia.tex` e use "Build LaTeX project" (receita pdflatex → bibtex → pdflatex × 2, já configurada em `.vscode/settings.json`). Precisa de uma distribuição LaTeX instalada (MiKTeX ou TeX Live).

## Regerar os diagramas

Os diagramas do documento estão em `documento_latex/img/*.pdf` (vetoriais). Para alterar um diagrama, edite a fonte e gere o PDF de novo, substituindo o arquivo de mesmo nome em `documento_latex/img/`:

```powershell
# Graphviz (https://graphviz.org) — casos de uso, atividades, classes, arquitetura e modelo de dados
cd docs/007/diagramas_fonte
dot -Tpdf ativ_bovino.dot -o ../documento_latex/img/ativ_bovino.pdf
dot -Tpdf casos_de_uso.dot -o ../documento_latex/img/casosDeUso.pdf
dot -Tpdf arquitetura.dot -o ../documento_latex/img/arquitetura.pdf

# Mermaid CLI (npm install -g @mermaid-js/mermaid-cli) — diagramas de sequência
mmdc -c mermaid_config.json -i seq_bovino.mmd -o ../documento_latex/img/seq_bovino.pdf --pdfFit -b white
```

Os demais têm o mesmo nome da fonte (`classes1.dot` → `classes1.pdf`, `dados3.dot` → `dados3.pdf` etc.).

## Correspondência dos casos de uso

O documento 007 agrupa os casos de uso no estilo "Gerenciar" pedido pelo professor. A documentação técnica em `docs/v4/banca/05_CASOS_DE_USO.md` detalha as mesmas operações em 32 casos de uso menores:

| Documento 007 | Documentação técnica (`docs/v4/banca/05`) |
| --- | --- |
| UC-01 Gerenciar Bovinos | UC06, UC07, UC08, UC09, UC10, UC11 |
| UC-02 Gerenciar Manejo | UC21 |
| UC-03 Gerenciar Pastos | UC13 |
| UC-04 Movimentar Bovinos | UC14, UC15 |
| UC-05 Gerenciar Vacinações | UC16, UC17, UC18, UC19 |
| UC-06 Gerenciar Medicamentos | UC20 |
| UC-07 Gerenciar Funcionários e Permissões | UC23, UC24, UC25, UC26 |
| UC-08 Gerenciar Atividades | UC27, UC28, UC29 |
| UC-09 Consultar Histórico | UC22 |
| UC-10 Gerenciar Autenticação e Configurações | UC01, UC02, UC03, UC04 |
| UC-11 Consultar Painel de Controle | UC05 |
| UC-12 Gerenciar Notificações | UC30 |
| UC-13 Retificar Registros | UC12 |
| UC-14 Gerenciar Propriedade | UC31, UC32 |
