# Documentação técnica para a banca — Gestão de Bovinos V4

Material extraído do código atual (versão `4.0.0-etapa3`, 03/12/2026), como base para a documentação acadêmica e os diagramas UML. Os números citados foram conferidos no código e nas execuções reais.

| Documento | Conteúdo | Base para |
|---|---|---|
| [01_ARQUITETURA.md](01_ARQUITETURA.md) | Camadas do backend e do frontend, comunicação HTTP/JSON, rotas e permissões | Diagrama de componentes / implantação |
| [02_TECNOLOGIAS.md](02_TECNOLOGIAS.md) | Tecnologias, versões efetivas e finalidade | Seção de tecnologias |
| [03_CLASSES.md](03_CLASSES.md) | 75 classes do backend: atributos, tipos, métodos, parâmetros, retornos, herança e dependências (**gerado**) | Diagrama de classes |
| [04_BANCO_DE_DADOS.md](04_BANCO_DE_DADOS.md) | 26 tabelas, campos, PK/FK, cardinalidades, CHECKs, índices e 122 triggers; diferença entre 27 e 26 tabelas (**gerado**) | Diagrama ER / modelo relacional |
| [05_CASOS_DE_USO.md](05_CASOS_DE_USO.md) | Atores, 32 casos de uso, permissões, pré e pós-condições, fluxos | Diagrama de casos de uso |
| [06_FLUXOS_OPERACIONAIS.md](06_FLUXOS_OPERACIONAIS.md) | Fluxos passo a passo com as chamadas à API e os efeitos no banco | Diagramas de atividade e de sequência |
| [07_ENDPOINTS_API.md](07_ENDPOINTS_API.md) | 91 rotas: método, rota, permissão, corpo, resposta, validações (**gerado**) | Especificação da API |
| [08_CAMPOS_E_COMANDOS.md](08_CAMPOS_E_COMANDOS.md) | Telas, rótulos exatos, limites, obrigatoriedade, botões e comportamentos | Protótipos / requisitos de interface |
| [09_MENSAGENS_SISTEMA.md](09_MENSAGENS_SISTEMA.md) | Mensagens reais de sucesso, confirmação e erro, com a condição de cada uma | Requisitos / manual |
| [10_RELATORIO_TESTES.md](10_RELATORIO_TESTES.md) | Testes executados, cenários, resultados esperados e obtidos, evidências, limitações | Capítulo de testes |

Os documentos **gerados** são produzidos por `python scripts/extrair_documentacao.py`, executado na raiz do projeto. Se o código mudar, rode o script de novo para mantê-los fiéis.

O documento acadêmico final (007), com o PDF, o projeto LaTeX e as fontes dos diagramas, está em [../../007/](../../007/README.md).

O relatório de encerramento da etapa está em [../ETAPA3_RELATORIO_FINAL.md](../ETAPA3_RELATORIO_FINAL.md).
