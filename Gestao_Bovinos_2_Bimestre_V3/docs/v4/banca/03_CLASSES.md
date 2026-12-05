# 03 — Classes do backend (extraídas do código)

> Documento **gerado automaticamente** por `scripts/extrair_documentacao.py` a partir de `backend/v4/gestao/` (análise sintática com `ast`). Não editar à mão: rode o script novamente.

**Totais:** 75 classes e 279 métodos em 25 módulos Python.

Legenda de visibilidade (convenção Python): `+` público, `-` interno (prefixo `_`). Python não tem modificadores de acesso; o prefixo `_` indica uso interno.

O frontend (React/TypeScript) é baseado em **componentes funcionais**, não em classes; ele está descrito em `01_ARQUITETURA.md` e `08_CAMPOS_E_COMANDOS.md`.


## Elementos de orientação a objetos efetivamente utilizados

| Elemento | Onde aparece no código |
|---|---|
| Classes e objetos | Toda a camada de serviços (`ServicoBovinos`, `ServicoPastos`...), repositórios (`RepositorioBovinos`...), `Aplicacao`, `BancoDados`, `Roteador` |
| Herança | `Servico` → 9 serviços; `Repositorio` → `RepositorioCadastro` → `RepositorioPastos`/`RepositorioTiposVacina`/`RepositorioMedicamentos`; `ErroAplicacao` → 11 exceções; `Campo` → `Texto`/`Email`/`Senha`/`Data`/`Decimal`...; `EnviadorEmail` → `EnviadorSMTP`/`EnviadorMemoria` |
| Polimorfismo (sobrescrita) | `Campo.limpar()` redefinido em cada tipo de campo; `EnviadorEmail.enviar()` (SMTP real × memória nos testes); `ErroPermissao.__init__` com mensagem padrão |
| Classe abstrata informal / método-modelo | `EnviadorEmail.enviar` lança `NotImplementedError`; `_CadastroSimples` implementa listar/criar/editar/inativar/reativar uma vez e as filhas só definem `modulo`, `esquema`, `repositorio` |
| Encapsulamento | Métodos internos com `_` (ex.: `_escrita`, `_validar_regras`); SQL isolado nos repositórios; `Contexto` imutável (`@dataclass(frozen=True)`) |
| Composição | `Aplicacao` cria e guarda `BancoDados`, `GerenciadorSenhas`, os 12 serviços e o `Roteador`; os serviços recebem `BancoDados` no construtor (injeção de dependência) |
| Associação/dependência | Serviços instanciam repositórios por transação (`RepositorioBovinos(con)`); controladores chamam serviços |
| Classes de dados | `@dataclass`: `Configuracao` (frozen), `Contexto` (frozen), `Requisicao`, `Resposta`, `Rota` |
| Métodos de classe / estáticos | `Configuracao.do_ambiente` (`@classmethod`); `Servico._escrita`, `Aplicacao._erro` (`@staticmethod`) |
| Propriedades | `Contexto.gerente` (`@property`) |
| Gerenciadores de contexto | `BancoDados.transacao()` e `leitura()` (`with ... as con`): transação com commit/rollback automático |
| Exceções personalizadas | Hierarquia `ErroAplicacao` com `status` HTTP por classe (400, 401, 403, 404, 405, 409, 413, 415, 429, 502, 503) |


## Herança (generalização)

| Classe filha | Classe mãe |
|---|---|
| `ServicoAutenticacao` | `Servico` |
| `Cpf` | `Campo` |
| `Telefone` | `Campo` |
| `ServicoEquipe` | `Servico` |
| `ServicoBovinos` | `Servico` |
| `ServicoPastos` | `Servico` |
| `ServicoMovimentacoes` | `Servico` |
| `_CadastroSimples` | `Servico` |
| `ServicoTiposVacina` | `_CadastroSimples` |
| `ServicoMedicamentos` | `_CadastroSimples` |
| `ServicoVacinacoes` | `Servico` |
| `ServicoManejos` | `Servico` |
| `ServicoAtividades` | `Servico` |
| `ServicoConsultas` | `Servico` |
| `RepositorioNotificacoes` | `Repositorio` |
| `ServicoNotificacoes` | `Servico` |
| `RepositorioCadastro` | `Repositorio` |
| `RepositorioFazendas` | `Repositorio` |
| `RepositorioUsuarios` | `Repositorio` |
| `RepositorioSessoes` | `Repositorio` |
| `RepositorioConvites` | `Repositorio` |
| `RepositorioPermissoes` | `Repositorio` |
| `RepositorioFuncionarios` | `Repositorio` |
| `RepositorioPastos` | `RepositorioCadastro` |
| `RepositorioBovinos` | `Repositorio` |
| `RepositorioMovimentacoes` | `Repositorio` |
| `RepositorioRetificacoes` | `Repositorio` |
| `RepositorioTiposVacina` | `RepositorioCadastro` |
| `RepositorioMedicamentos` | `RepositorioCadastro` |
| `RepositorioVacinacoes` | `Repositorio` |
| `RepositorioManejos` | `Repositorio` |
| `RepositorioAtividades` | `Repositorio` |
| `RepositorioHistorico` | `Repositorio` |
| `RepositorioAuditoria` | `Repositorio` |
| `Texto` | `Campo` |
| `Email` | `Texto` |
| `Senha` | `Campo` |
| `Escolha` | `Campo` |
| `Data` | `Campo` |
| `Decimal` | `Campo` |
| `Inteiro` | `Campo` |
| `Booleano` | `Campo` |
| `ListaIds` | `Campo` |
| `Mapa` | `Campo` |
| `ErroAplicacao` | `Exception` |
| `ErroValidacao` | `ErroAplicacao` |
| `ErroAutenticacao` | `ErroAplicacao` |
| `ErroPermissao` | `ErroAplicacao` |
| `ErroNaoEncontrado` | `ErroAplicacao` |
| `ErroMetodo` | `ErroAplicacao` |
| `ErroConflito` | `ErroAplicacao` |
| `ErroCorpoGrande` | `ErroAplicacao` |
| `ErroTipoConteudo` | `ErroAplicacao` |
| `ErroMuitasTentativas` | `ErroAplicacao` |
| `ErroServicoExterno` | `ErroAplicacao` |
| `ErroIndisponivel` | `ErroAplicacao` |
| `ErroConfiguracao` | `Exception` |
| `EnviadorSMTP` | `EnviadorEmail` |
| `EnviadorMemoria` | `EnviadorEmail` |

## Dependências entre classes (uso/associação)

Classes do projeto referenciadas no corpo de cada classe (instanciação, chamada ou tipo). Útil para as setas de dependência do diagrama de classes.

| Classe | Usa |
|---|---|
| `AdaptadorV3` | `ErroConflito`, `ErroNaoEncontrado`, `ErroValidacao`, `RepositorioAtividades`, `RepositorioBovinos`, `RepositorioFuncionarios`, `RepositorioHistorico`, `RepositorioManejos`, `RepositorioPastos`, `RepositorioTiposVacina`, `RepositorioUsuarios`, `RepositorioVacinacoes` |
| `Aplicacao` | `BancoDados`, `Configuracao`, `EnviadorEmail`, `ErroAplicacao`, `ErroMuitasTentativas`, `GerenciadorSenhas`, `Requisicao`, `Resposta`, `Roteador`, `ServicoAtividades`, `ServicoAutenticacao`, `ServicoBovinos`, `ServicoConsultas`, `ServicoEquipe`, `ServicoManejos`, `ServicoMedicamentos`, `ServicoMovimentacoes`, `ServicoNotificacoes`, `ServicoPastos`, `ServicoTiposVacina`, `ServicoVacinacoes` |
| `BancoDados` | `ErroConfiguracao` |
| `Campo` | `ErroValidacao` |
| `Contexto` | `ErroConflito`, `ErroPermissao` |
| `EnviadorSMTP` | `Configuracao` |
| `Esquema` | `Campo`, `ErroValidacao` |
| `LimitadorLogin` | `Configuracao`, `ErroMuitasTentativas`, `RepositorioAuditoria` |
| `RepositorioBovinos` | `ErroNaoEncontrado` |
| `RepositorioCadastro` | `ErroNaoEncontrado` |
| `RepositorioFuncionarios` | `ErroNaoEncontrado` |
| `RepositorioNotificacoes` | `Contexto` |
| `RepositorioUsuarios` | `ErroNaoEncontrado` |
| `RepositorioVacinacoes` | `ErroNaoEncontrado` |
| `Requisicao` | `Campo`, `ErroValidacao` |
| `Roteador` | `ErroMetodo`, `ErroNaoEncontrado`, `Rota` |
| `Servico` | `BancoDados`, `Contexto` |
| `ServicoAtividades` | `Contexto`, `ErroConflito`, `ErroNaoEncontrado`, `ErroPermissao`, `RepositorioAtividades`, `RepositorioBovinos`, `RepositorioFuncionarios`, `RepositorioPastos` |
| `ServicoAutenticacao` | `Configuracao`, `Contexto`, `ErroAutenticacao`, `ErroConflito`, `ErroValidacao`, `GerenciadorSenhas`, `LimitadorLogin`, `RepositorioAuditoria`, `RepositorioConvites`, `RepositorioFazendas`, `RepositorioFuncionarios`, `RepositorioPermissoes`, `RepositorioSessoes`, `RepositorioUsuarios` |
| `ServicoBovinos` | `Contexto`, `ErroConflito`, `ErroValidacao`, `Esquema`, `RepositorioBovinos`, `RepositorioRetificacoes` |
| `ServicoConsultas` | `Contexto`, `RepositorioAuditoria`, `RepositorioHistorico` |
| `ServicoEquipe` | `Configuracao`, `Contexto`, `EnviadorEmail`, `ErroConflito`, `ErroNaoEncontrado`, `ErroServicoExterno`, `ErroValidacao`, `Esquema`, `RepositorioConvites`, `RepositorioFazendas`, `RepositorioFuncionarios`, `RepositorioPermissoes`, `RepositorioUsuarios` |
| `ServicoManejos` | `Contexto`, `ErroConflito`, `ErroNaoEncontrado`, `ErroValidacao`, `RepositorioBovinos`, `RepositorioManejos`, `RepositorioMedicamentos` |
| `ServicoMedicamentos` | `RepositorioMedicamentos` |
| `ServicoMovimentacoes` | `Contexto`, `ErroConflito`, `ErroNaoEncontrado`, `ErroValidacao`, `RepositorioBovinos`, `RepositorioMovimentacoes`, `RepositorioPastos` |
| `ServicoNotificacoes` | `Contexto`, `ErroNaoEncontrado`, `Esquema`, `RepositorioNotificacoes` |
| `ServicoPastos` | `Contexto`, `ErroConflito`, `Esquema`, `RepositorioPastos` |
| `ServicoTiposVacina` | `ErroValidacao`, `RepositorioTiposVacina` |
| `ServicoVacinacoes` | `Contexto`, `ErroConflito`, `ErroNaoEncontrado`, `ErroValidacao`, `RepositorioBovinos`, `RepositorioTiposVacina`, `RepositorioVacinacoes` |
| `_CadastroSimples` | `Contexto`, `ErroConflito`, `Esquema` |

## Composição da aplicação

`Aplicacao.__init__` (arquivo `gestao/aplicacao.py`) monta o sistema inteiro:

```
Aplicacao
 ├── config: Configuracao
 ├── banco: BancoDados ──────────────► (arquivo SQLite)
 ├── senhas: GerenciadorSenhas
 ├── autenticacao: ServicoAutenticacao ─► LimitadorLogin
 ├── equipe: ServicoEquipe ─────────────► EnviadorEmail (SMTP ou nenhum)
 ├── bovinos: ServicoBovinos      ├── pastos: ServicoPastos       ├── movimentacoes: ServicoMovimentacoes
 ├── tipos_vacina: ServicoTiposVacina   ├── vacinacoes: ServicoVacinacoes
 ├── medicamentos: ServicoMedicamentos  ├── manejos: ServicoManejos
 ├── atividades: ServicoAtividades      ├── consultas: ServicoConsultas
 ├── notificacoes: ServicoNotificacoes
 └── roteador: Roteador ── rotas registradas por controladores.registrar() e compat_v3.registrar()
```

Cardinalidade: 1 `Aplicacao` compõe exatamente 1 instância de cada serviço; cada serviço associa-se a 1 `BancoDados`.
Os repositórios são criados por operação (1 serviço usa 0..N repositórios, cada um ligado a 1 conexão).


## Infraestrutura HTTP e composição


### Módulo `gestao/servidor_http.py`

_Servidor HTTP (biblioteca padrão): API JSON + arquivos estáticos do frontend._

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| + `criar_manipulador` | `app: Aplicacao` | `não anotado` |
| + `criar_servidor` | `app: Aplicacao, host: str \| None = None, porta: int \| None = None` | `ThreadingHTTPServer` |


### Módulo `gestao/aplicacao.py`

_Composição da aplicação: serviços, rotas, autenticação e tratamento de erros._

#### Classe `Aplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `config` | `Configuracao` | `config` | de instância |
| + `banco` | `—` | `BancoDados(config.caminho_banco)` | de instância |
| + `senhas` | `—` | `GerenciadorSenhas(config.pbkdf2_iteracoes)` | de instância |
| + `autenticacao` | `—` | `ServicoAutenticacao(self.banco, config, self.senhas)` | de instância |
| + `equipe` | `—` | `ServicoEquipe(self.banco, config, enviador)` | de instância |
| + `bovinos` | `—` | `ServicoBovinos(self.banco)` | de instância |
| + `pastos` | `—` | `ServicoPastos(self.banco)` | de instância |
| + `movimentacoes` | `—` | `ServicoMovimentacoes(self.banco)` | de instância |
| + `tipos_vacina` | `—` | `ServicoTiposVacina(self.banco)` | de instância |
| + `vacinacoes` | `—` | `ServicoVacinacoes(self.banco)` | de instância |
| + `medicamentos` | `—` | `ServicoMedicamentos(self.banco)` | de instância |
| + `manejos` | `—` | `ServicoManejos(self.banco)` | de instância |
| + `atividades` | `—` | `ServicoAtividades(self.banco)` | de instância |
| + `consultas` | `—` | `ServicoConsultas(self.banco)` | de instância |
| + `notificacoes` | `—` | `ServicoNotificacoes(self.banco, config.notificacoes_interval` | de instância |
| + `roteador` | `—` | `Roteador()` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `config: Configuracao, enviador: EnviadorEmail \| None \| object = _AUSENTE` | `não anotado` | construtor |
| + `processar` | `req: Requisicao` | `Resposta` |  |
| - `_erro` | `exc: ErroAplicacao` | `Resposta` | @staticmethod |


### Módulo `gestao/rotas.py`

_Roteamento simples por método + caminho com parâmetros ({id})._

#### Classe `Requisicao`

- decoradores: `@dataclass`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `metodo` | `str` |  | de instância (dataclass) |
| + `caminho` | `str` |  | de instância (dataclass) |
| + `query` | `dict` | `field(default_factory=dict)` | de instância (dataclass) |
| + `corpo` | `object` | `None` | de instância (dataclass) |
| + `token` | `str \| None` | `None` | de instância (dataclass) |
| + `ip` | `str \| None` | `None` | de instância (dataclass) |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `filtros` | `campos: dict[str, Campo]` | `dict` | Valida a query string: só parâmetros declarados são aceitos. |

#### Classe `Resposta`

- decoradores: `@dataclass`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `int` |  | de instância (dataclass) |
| + `corpo` | `object` |  | de instância (dataclass) |
| + `cabecalhos` | `dict` | `field(default_factory=dict)` | de instância (dataclass) |

#### Classe `Rota`

- decoradores: `@dataclass`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `metodo` | `str` |  | de instância (dataclass) |
| + `modelo` | `str` |  | de instância (dataclass) |
| + `regex` | `re.Pattern` |  | de instância (dataclass) |
| + `acao` | `Callable` |  | de instância (dataclass) |
| + `autenticada` | `bool` | `True` | de instância (dataclass) |

#### Classe `Roteador`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `rotas` | `list[Rota]` | `[]` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `—` | `não anotado` | construtor |
| + `adicionar` | `metodo: str, modelo: str, acao: Callable, autenticada: bool = True` | `None` |  |
| + `resolver` | `metodo: str, caminho: str` | `tuple[Rota, dict]` |  |


### Módulo `gestao/config.py`

_Configuração lida do ambiente (sem valores secretos no código)._

#### Classe `Configuracao`

- decoradores: `@dataclass(frozen=True)`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `caminho_banco` | `Path` |  | de instância (dataclass) |
| + `host` | `str` | `'127.0.0.1'` | de instância (dataclass) |
| + `porta` | `int` | `8000` | de instância (dataclass) |
| + `diretorio_frontend` | `Path` | `RAIZ_PROJETO / 'frontend' / 'dist'` | de instância (dataclass) |
| + `pbkdf2_iteracoes` | `int` | `600000` | de instância (dataclass) |
| + `sessao_horas` | `int` | `24` | de instância (dataclass) |
| + `convite_horas` | `int` | `48` | de instância (dataclass) |
| + `tamanho_maximo_corpo` | `int` | `64 * 1024` | de instância (dataclass) |
| + `login_max_falhas_email` | `int` | `5` | de instância (dataclass) |
| + `login_max_falhas_ip` | `int` | `30` | de instância (dataclass) |
| + `login_janela_minutos` | `int` | `15` | de instância (dataclass) |
| + `smtp_host` | `str \| None` | `None` | de instância (dataclass) |
| + `smtp_porta` | `int` | `465` | de instância (dataclass) |
| + `smtp_usuario` | `str \| None` | `None` | de instância (dataclass) |
| + `smtp_senha` | `str \| None` | `None` | de instância (dataclass) |
| + `smtp_remetente` | `str \| None` | `None` | de instância (dataclass) |
| + `url_publica` | `str` | `''` | de instância (dataclass) |
| + `notificacoes_intervalo_segundos` | `int` | `15` | de instância (dataclass) |
| + `confiar_proxy` | `bool` | `False` | de instância (dataclass) |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `do_ambiente` | `env = None` | `'Configuracao'` | @classmethod |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_inteiro` | `env, nome, padrao, minimo = 1` | `não anotado` |


## Controladores (API REST V4 e adaptador V3)


### Módulo `gestao/controladores.py`

_Controladores da API V4 (REST, prefixo /api/v4)._

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_lista` | `itens: list` | `dict` |
| - `_criado` | `corpo` | `Resposta` |
| + `registrar` | `r: Roteador, app` | `None` |
| - `_cadastro` | `r: Roteador, prefixo: str, servico` | `None` |


### Módulo `gestao/compat_v3.py`

_Camada de adaptação: mantém a API da V3 (/api/state, /api/save, /api/batch ...)_

#### Classe `AdaptadorV3`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `app` | `—` | `app` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `app` | `não anotado` | construtor |
| - `_bovino` | `ctx, identificacao` | `dict` |  |
| - `_ids_bovinos` | `ctx, identificacoes` | `list[str]` |  |
| - `_tipo_vacina` | `ctx, nome` | `str` |  |
| + `estado` | `ctx` | `dict` |  |
| + `salvar` | `ctx, corpo` | `dict` |  |
| - `_salvar_bovino` | `ctx, d` | `não anotado` |  |
| - `_salvar_pasto` | `ctx, d` | `não anotado` |  |
| - `_salvar_vacina` | `ctx, d` | `não anotado` |  |
| - `_salvar_vacinacao` | `ctx, d` | `não anotado` |  |
| - `_salvar_tarefa` | `ctx, d` | `não anotado` |  |
| - `_salvar_movimento` | `ctx, d` | `não anotado` |  |
| - `_salvar_manejo` | `ctx, d` | `não anotado` |  |
| + `lote` | `ctx, corpo` | `dict` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_exigir_objeto` | `valor, rotulo = 'data'` | `dict` |
| - `_somente` | `dados: dict, permitidos: set` | `None` |
| - `_numero` | `v` | `não anotado` |
| - `_sexo_vacina` | `valor` | `não anotado` |
| + `registrar` | `r: Roteador, app` | `None` |


## Serviços (regras de negócio)


### Módulo `gestao/servicos/base.py`

#### Classe `Servico`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `banco` | `BancoDados` | `banco` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `banco: BancoDados` | `não anotado` | construtor |
| - `_escrita` | `ctx: Contexto, *permissoes: str` | `None` | @staticmethod; Pré-condições de toda escrita: permissão e fazenda ativa. |


### Módulo `gestao/servicos/autenticacao.py`

_Cadastro do fazendeiro, aceite de convite, login, sessão e senha._

#### Classe `LimitadorLogin`

- Limita falhas de login por e-mail e por IP numa janela de tempo.

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `banco, config: Configuracao` | `não anotado` | construtor |
| + `verificar` | `email: str, ip: str \| None` | `None` |  |

#### Classe `ServicoAutenticacao`

- herda de `Servico`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `config` | `Configuracao` | `config` | de instância |
| + `senhas` | `GerenciadorSenhas` | `senhas` | de instância |
| + `limitador` | `—` | `LimitadorLogin(banco, config)` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `banco, config: Configuracao, senhas: GerenciadorSenhas` | `não anotado` | construtor |
| + `cadastrar_fazendeiro` | `dados, ip = None` | `dict` |  |
| + `aceitar_convite` | `dados, ip = None` | `dict` |  |
| + `login` | `dados, ip = None` | `dict` |  |
| + `autenticar` | `token: str \| None, ip = None` | `Contexto` |  |
| + `logout` | `ctx: Contexto` | `dict` |  |
| + `sessao` | `ctx: Contexto` | `dict` |  |
| + `alterar_senha` | `ctx: Contexto, dados` | `dict` |  |


### Módulo `gestao/servicos/equipe.py`

_Fazenda, funcionários (com acesso opcional), convites e permissões individuais._

#### Classe `Cpf`

- herda de `Campo`
- CPF opcional: aceita com ou sem pontuação; grava só os 11 dígitos e confere os dígitos verificadores.

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Telefone`

- herda de `Campo`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `ServicoEquipe`

- herda de `Servico`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `config` | `Configuracao` | `config` | de instância |
| + `enviador` | `EnviadorEmail \| None` | `enviador` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `banco, config: Configuracao, enviador: EnviadorEmail \| None` | `não anotado` | construtor |
| + `obter_fazenda` | `ctx: Contexto` | `dict` |  |
| + `alterar_fazenda` | `ctx: Contexto, dados` | `dict` |  |
| + `inativar_fazenda` | `ctx: Contexto, dados` | `dict` |  |
| + `reativar_fazenda` | `ctx: Contexto, dados` | `dict` |  |
| + `listar_funcionarios` | `ctx: Contexto, ativo = None` | `list[dict]` |  |
| + `obter_funcionario` | `ctx: Contexto, funcionario_id` | `dict` |  |
| + `criar_funcionario` | `ctx: Contexto, dados` | `dict` |  |
| + `editar_funcionario` | `ctx: Contexto, funcionario_id, dados` | `dict` |  |
| + `inativar_funcionario` | `ctx: Contexto, funcionario_id, dados` | `dict` |  |
| + `reativar_funcionario` | `ctx: Contexto, funcionario_id, dados` | `dict` |  |
| + `conceder_acesso` | `ctx: Contexto, funcionario_id, dados` | `dict` |  |
| + `revogar_acesso` | `ctx: Contexto, funcionario_id, dados` | `dict` |  |
| + `reenviar_convite` | `ctx: Contexto, funcionario_id, dados` | `dict` |  |
| + `convidar` | `ctx: Contexto, dados` | `dict` | Convite por e-mail (compatível com a Etapa 2 e com a V3). |
| + `listar_convites` | `ctx: Contexto` | `list[dict]` |  |
| + `cancelar_convite` | `ctx: Contexto, convite_id, dados` | `dict` |  |
| - `_criar_convite` | `con, ctx: Contexto, funcionario_id, email` | `dict` |  |
| - `_entregar_convite` | `ctx: Contexto, convite: dict, lancar: bool` | `dict` | Envia o convite FORA da transação. Sem SMTP configurado, devolve o código ao gerente |
| - `_validar_datas` | `d: dict` | `None` | @staticmethod |
| - `_validar_unicos` | `repo: RepositorioFuncionarios, ctx: Contexto, d: dict, ignorar_id = None` | `None` | @staticmethod |
| + `listar_usuarios` | `ctx: Contexto` | `list[dict]` |  |
| - `_funcionario_do_usuario` | `ctx: Contexto, usuario_id` | `dict` |  |
| + `inativar_usuario` | `ctx: Contexto, usuario_id, dados` | `dict` | Inativar a conta = revogar o acesso do funcionário (o cadastro continua ativo). |
| + `reativar_usuario` | `ctx: Contexto, usuario_id, dados` | `dict` |  |
| + `catalogo_permissoes` | `ctx: Contexto` | `list[dict]` |  |
| - `_permissoes` | `con, f: dict` | `dict` | @staticmethod |
| + `permissoes_funcionario` | `ctx: Contexto, funcionario_id` | `dict` |  |
| + `definir_permissoes_funcionario` | `ctx: Contexto, funcionario_id, dados` | `dict` | Concede (true) ou retira (false) permissões individuais (menor privilégio). |
| - `_gravar_permissoes` | `con, ctx: Contexto, funcionario_id, escolhas: dict, f: dict \| None = None` | `str` |  |
| + `permissoes_usuario` | `ctx: Contexto, usuario_id` | `dict` |  |
| + `definir_permissoes` | `ctx: Contexto, usuario_id, dados` | `dict` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_resposta` | `f: dict \| None` | `dict \| None` |


### Módulo `gestao/servicos/rebanho.py`

_Cadastro de bovinos, baixa (venda/morte), inativação e retificação._

#### Classe `ServicoBovinos`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `ctx: Contexto, filtros: dict` | `list[dict]` |  |
| + `pesquisar` | `ctx: Contexto, filtros: dict, pagina: int = 1, por_pagina: int = 50` | `dict` | Pesquisa paginada (evita carregar o rebanho inteiro nas telas). |
| + `obter` | `ctx: Contexto, bovino_id` | `dict` |  |
| + `criar` | `ctx: Contexto, dados` | `dict` |  |
| + `editar` | `ctx: Contexto, bovino_id, dados` | `dict` |  |
| + `registrar_baixa` | `ctx: Contexto, bovino_id, dados` | `dict` |  |
| + `inativar` | `ctx: Contexto, bovino_id, dados` | `dict` |  |
| + `reativar` | `ctx: Contexto, bovino_id, dados` | `dict` |  |
| + `retificar` | `ctx: Contexto, bovino_id, dados` | `dict` | Correção extraordinária autorizada pelo gerente (uso único, auditada). |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_resposta` | `b: dict \| None` | `dict \| None` |
| + `cancelar_agendamentos_pendentes` | `con, ctx: Contexto, bovino_id: str, motivo: str` | `None` |


### Módulo `gestao/servicos/pastos.py`

_Pastos e Movimentação de Pastos (alocação inicial, transferências e estorno)._

#### Classe `ServicoPastos`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `ctx: Contexto, ativo = None` | `list[dict]` |  |
| + `obter` | `ctx: Contexto, pasto_id` | `dict` |  |
| + `criar` | `ctx: Contexto, dados` | `dict` |  |
| + `editar` | `ctx: Contexto, pasto_id, dados` | `dict` |  |
| + `inativar` | `ctx: Contexto, pasto_id, dados` | `dict` |  |
| + `reativar` | `ctx: Contexto, pasto_id, dados` | `dict` |  |

#### Classe `ServicoMovimentacoes`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `ctx: Contexto, filtros: dict` | `list[dict]` |  |
| + `movimentar` | `ctx: Contexto, dados` | `dict` | Alocação inicial e/ou transferência de um ou vários animais (atômico). |
| + `estornar` | `ctx: Contexto, mov_id, dados` | `dict` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_pasto_resposta` | `p: dict` | `dict` |
| + `registrar_saida_do_pasto` | `con, ctx: Contexto, bovino: dict, motivo: str` | `None` |


### Módulo `gestao/servicos/sanidade.py`

_Tipos de vacina, vacinações (direta ou agendada), medicamentos e manejo._

#### Classe `_CadastroSimples`

- herda de `Servico`
- Criação, edição, inativação e reativação de cadastros com nome único entre os ativos.

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `repositorio` | `—` | `None` | de classe |
| + `esquema` | `Esquema` | `None` | de classe |
| + `modulo` | `—` | `''` | de classe |
| + `nome_unico` | `—` | `'cadastro ativo'` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| - `_validar_regras` | `dados: dict` | `None` |  |
| - `_resp` | `r` | `não anotado` |  |
| + `listar` | `ctx: Contexto, ativo = None` | `não anotado` |  |
| + `obter` | `ctx: Contexto, rid` | `não anotado` |  |
| + `criar` | `ctx: Contexto, dados` | `não anotado` |  |
| + `editar` | `ctx: Contexto, rid, dados` | `não anotado` |  |
| + `inativar` | `ctx: Contexto, rid, dados` | `não anotado` |  |
| + `reativar` | `ctx: Contexto, rid, dados` | `não anotado` |  |

#### Classe `ServicoTiposVacina`

- herda de `_CadastroSimples`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `repositorio` | `—` | `RepositorioTiposVacina` | de classe |
| + `esquema` | `—` | `ESQ_TIPO_VACINA` | de classe |
| + `modulo` | `—` | `'vacinas'` | de classe |
| + `nome_unico` | `—` | `'uma vacina ativa'` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| - `_validar_regras` | `d` | `não anotado` |  |

#### Classe `ServicoMedicamentos`

- herda de `_CadastroSimples`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `repositorio` | `—` | `RepositorioMedicamentos` | de classe |
| + `esquema` | `—` | `ESQ_MEDICAMENTO` | de classe |
| + `modulo` | `—` | `'medicamentos'` | de classe |
| + `nome_unico` | `—` | `'um medicamento ativo'` | de classe |

#### Classe `ServicoVacinacoes`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `ctx: Contexto, filtros: dict` | `list[dict]` |  |
| - `_tipo_ativo` | `con, ctx, tipo_id` | `dict` | @staticmethod |
| - `_bovino_apto` | `con, ctx, bovino_id` | `dict` | @staticmethod |
| - `_criterios` | `tipo: dict, b: dict, data: str` | `None` | @staticmethod |
| - `_intervalos` | `con, tipo: dict, b: dict, data: str, agendamento = False` | `int` | @staticmethod; Valida dose única, duplicidade e intervalo mínimo. Retorna o número da dose. |
| + `agendar` | `ctx: Contexto, dados` | `dict` |  |
| + `aplicar` | `ctx: Contexto, dados` | `dict` | Vacinação direta (individual ou coletiva). Cumpre o agendamento pendente, se houver. |
| + `aplicar_agendada` | `ctx: Contexto, vacinacao_id, dados` | `dict` |  |
| - `_registrar_aplicacao` | `con, ctx, tipo, b, d, pendente, retifica = None` | `str` |  |
| + `cancelar` | `ctx: Contexto, vacinacao_id, dados` | `dict` |  |
| + `anular` | `ctx: Contexto, vacinacao_id, dados` | `dict` |  |
| - `_anular` | `con, ctx, vacinacao_id, motivo` | `dict` | @staticmethod |
| + `retificar` | `ctx: Contexto, vacinacao_id, dados` | `dict` | Anula a aplicação errada e lança a correta, ligada à anulada (histórico preservado). |

#### Classe `ServicoManejos`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `ctx: Contexto, filtros: dict` | `list[dict]` |  |
| + `registrar` | `ctx: Contexto, dados` | `dict` |  |
| + `anular` | `ctx: Contexto, manejo_id, dados` | `dict` |  |


### Módulo `gestao/servicos/atividades.py`

_Atividades (as "tarefas" da V3): distribuição, lançamento, conclusão e cancelamento._

#### Classe `ServicoAtividades`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `ctx: Contexto, filtros: dict \| None = None` | `list[dict]` |  |
| - `_funcionario_ativo` | `con, ctx, funcionario_id, rotulo` | `dict` | @staticmethod |
| - `_vinculos` | `con, ctx, d` | `None` | @staticmethod |
| + `criar` | `ctx: Contexto, dados` | `dict` | Distribui uma atividade a um funcionário (com ou sem acesso ao sistema). |
| + `registrar_realizada` | `ctx: Contexto, dados` | `dict` | Lança uma atividade JÁ EXECUTADA (ex.: por um diarista sem acesso ao sistema). |
| - `_pendente` | `con, ctx, atividade_id` | `dict` |  |
| + `concluir` | `ctx: Contexto, atividade_id, dados` | `dict` | O responsável conclui a própria atividade; quem distribui atividades pode registrar |
| + `cancelar` | `ctx: Contexto, atividade_id, dados` | `dict` |  |


### Módulo `gestao/servicos/consultas.py`

_Histórico, auditoria e indicadores do painel — sempre dados reais do banco._

#### Classe `ServicoConsultas`

- herda de `Servico`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `historico` | `ctx: Contexto, bovino_id = None, limite = 1000` | `list[dict]` |  |
| + `auditoria` | `ctx: Contexto, filtros: dict, limite = 1000` | `list[dict]` |  |
| + `indicadores` | `ctx: Contexto` | `dict` | Indicadores do painel (leitura única e consistente). Cada seção só é |


### Módulo `gestao/servicos/notificacoes.py`

_Central de notificações internas (somente dados reais do banco)._

#### Classe `RepositorioNotificacoes`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `abertas_pendencias` | `fazenda_id` | `dict` |  |
| + `inserir` | `fazenda_id, dados: dict` | `str` |  |
| + `atualizar` | `notificacao_id, campos: dict` | `não anotado` |  |
| + `resolver` | `notificacao_id` | `não anotado` |  |
| - `_visiveis` | `ctx: Contexto` | `não anotado` | @staticmethod; Cláusula de visibilidade: destinatário específico OU permissão; nunca o próprio ato. |
| + `listar` | `ctx: Contexto, filtros: dict, limite = 200` | `list[dict]` |  |
| + `contar_nao_lidas` | `ctx: Contexto` | `dict` |  |
| + `visivel` | `ctx: Contexto, notificacao_id` | `bool` |  |
| + `marcar_lida` | `notificacao_id, usuario_id` | `None` |  |
| + `marcar_todas` | `ctx: Contexto, prioridade = None` | `int` |  |

#### Classe `ServicoNotificacoes`

- herda de `Servico`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `intervalo` | `int` | `intervalo_segundos` | de instância |
| - `_ultima` | `dict[str, float]` | `{}` | de instância |
| - `_trava` | `—` | `threading.Lock()` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `banco, intervalo_segundos: int = 15` | `não anotado` | construtor |
| + `sincronizar` | `fazenda_id: str, forcar: bool = False` | `dict` | Recalcula as pendências da fazenda: cria novas, atualiza textos e resolve as encerradas. |
| + `listar` | `ctx: Contexto, filtros: dict` | `dict` |  |
| + `contador` | `ctx: Contexto` | `dict` |  |
| + `marcar_lida` | `ctx: Contexto, notificacao_id, dados` | `dict` |  |
| + `marcar_todas` | `ctx: Contexto, dados` | `dict` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_dm` | `d: str` | `str` |
| - `_plural` | `n: int, singular: str, plural: str` | `str` |
| + `reforcos` | `con, fazenda_id, ate: str` | `list[dict]` |
| + `calcular_pendencias` | `con, fazenda_id: str, hoje: date` | `dict[str, dict]` |
| - `_evento` | `con, ctx: Contexto, chave, tipo, prioridade, titulo, mensagem, link, permissao = None, destinatario_id = None, entidade = None, registro_id = None` | `None` |
| + `notificar_baixa` | `con, ctx: Contexto, bovino: dict, condicao: str, data_baixa: str, motivo: str` | `None` |
| + `notificar_movimentacao` | `con, ctx: Contexto, destino: dict, bovinos: list[dict], referencia: str, motivo: str` | `None` |
| + `notificar_atividade` | `con, ctx: Contexto, atividade: dict` | `None` |
| + `notificar_permissoes` | `con, ctx: Contexto, funcionario: dict, resumo: str` | `None` |


## Repositórios (acesso a dados SQL)


### Módulo `gestao/repositorios.py`

_Acesso a dados (SQL). Toda consulta é filtrada pela fazenda do usuário._

#### Classe `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `con` | `sqlite3.Connection` | `con` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `con: sqlite3.Connection` | `não anotado` | construtor |
| - `_um` | `sql, *p` | `dict \| None` |  |
| - `_todos` | `sql, *p` | `list[dict]` |  |
| - `_valor` | `sql, *p` | `não anotado` |  |
| - `_inserir` | `tabela: str, dados: dict` | `None` |  |

#### Classe `RepositorioCadastro`

- herda de `Repositorio`
- Cadastros com ativação/inativação (pastos, tipos de vacina, medicamentos).

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `tabela` | `—` | `''` | de classe |
| + `rotulo` | `—` | `'Registro'` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id, registro_id` | `dict \| None` |  |
| + `exigir` | `fazenda_id, registro_id` | `dict` |  |
| + `listar` | `fazenda_id, ativo: int \| None = None` | `list[dict]` |  |
| + `inserir` | `fazenda_id, usuario_id, dados: dict` | `str` |  |
| + `atualizar` | `fazenda_id, registro_id, usuario_id, campos: dict` | `None` |  |
| + `inativar` | `fazenda_id, registro_id, usuario_id, motivo` | `None` |  |
| + `reativar` | `fazenda_id, registro_id, usuario_id` | `None` |  |
| + `nome_em_uso` | `fazenda_id, nome, ignorar_id = None` | `bool` |  |

#### Classe `RepositorioFazendas`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id` | `não anotado` |  |
| + `inserir` | `nome` | `str` |  |
| + `atualizar_nome` | `fazenda_id, nome, usuario_id` | `não anotado` |  |
| + `definir_ativo` | `fazenda_id, ativo: bool, usuario_id, motivo = None` | `não anotado` |  |

#### Classe `RepositorioUsuarios`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `COLUNAS_PUBLICAS` | `—` | `'id, fazenda_id, email, nome, perfil, ativo, inativado_em, m` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `por_email` | `email` | `não anotado` |  |
| + `email_existe` | `email` | `bool` |  |
| + `obter` | `fazenda_id, usuario_id` | `não anotado` |  |
| + `exigir` | `fazenda_id, usuario_id` | `não anotado` |  |
| + `senha_hash` | `usuario_id` | `não anotado` |  |
| + `listar` | `fazenda_id, somente_ativos = False` | `não anotado` |  |
| + `inserir` | `fazenda_id, email, nome, senha_hash, perfil, criado_por = None` | `str` |  |
| + `registrar_login` | `usuario_id` | `não anotado` |  |
| + `alterar_senha` | `usuario_id, senha_hash` | `não anotado` |  |
| + `definir_ativo` | `fazenda_id, usuario_id, ativo: bool, por, motivo = None` | `não anotado` |  |

#### Classe `RepositorioSessoes`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `criar` | `token_hash, usuario_id, expira_em` | `não anotado` |  |
| + `obter_valida` | `token_hash` | `não anotado` |  |
| + `revogar` | `token_hash, motivo` | `não anotado` |  |
| + `revogar_do_usuario` | `usuario_id, motivo, exceto = None` | `não anotado` |  |

#### Classe `RepositorioConvites`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `criar` | `fazenda_id, codigo_hash, email, criado_por, expira_em, funcionario_id` | `str` |  |
| + `cancelar_do_funcionario` | `funcionario_id, usuario_id` | `não anotado` |  |
| + `valido` | `codigo_hash, email` | `não anotado` |  |
| + `obter` | `fazenda_id, convite_id` | `não anotado` |  |
| + `marcar_usado` | `convite_id, usuario_id` | `não anotado` |  |
| + `cancelar` | `convite_id, usuario_id` | `não anotado` |  |
| + `cancelar_pendentes` | `fazenda_id, email, usuario_id` | `não anotado` |  |
| + `listar` | `fazenda_id` | `não anotado` |  |

#### Classe `RepositorioPermissoes`

- herda de `Repositorio`
- Permissões efetivas = padrão do perfil + concessões/retiradas do FUNCIONÁRIO.

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `catalogo` | `—` | `não anotado` |  |
| + `padrao` | `perfil` | `set` |  |
| + `especificas` | `funcionario_id` | `dict` |  |
| + `efetivas` | `funcionario_id, perfil` | `set` |  |
| + `definir` | `fazenda_id, funcionario_id, permissao, concedida: bool, por` | `bool` | Grava a escolha; devolve True se algo mudou. |

#### Classe `RepositorioFuncionarios`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `SELECT` | `—` | `"SELECT f.id, f.nome, f.funcao, f.tipo_vinculo, f.telefone, ` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id, funcionario_id` | `não anotado` |  |
| + `exigir` | `fazenda_id, funcionario_id` | `não anotado` |  |
| + `por_usuario` | `usuario_id` | `não anotado` |  |
| + `listar` | `fazenda_id, ativo = None` | `não anotado` |  |
| + `cpf_em_uso` | `fazenda_id, cpf, ignorar_id = None` | `bool` |  |
| + `email_em_uso` | `email, ignorar_id = None` | `bool` | E-mail já usado por outro funcionário com acesso ou por uma conta de outra pessoa. |
| + `inserir` | `fazenda_id, usuario_id, dados: dict` | `str` |  |
| + `atualizar` | `fazenda_id, funcionario_id, usuario_id, campos: dict` | `não anotado` |  |
| + `inativar` | `fazenda_id, funcionario_id, usuario_id, motivo, data_encerramento` | `não anotado` |  |
| + `reativar` | `fazenda_id, funcionario_id, usuario_id` | `não anotado` |  |

#### Classe `RepositorioPastos`

- herda de `RepositorioCadastro`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `tabela` | `—` | `'pastos'` | de classe |
| + `rotulo` | `—` | `'Pasto'` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `ocupacao` | `pasto_id` | `int` |  |
| + `listar_com_ocupacao` | `fazenda_id, ativo = None` | `não anotado` |  |

#### Classe `RepositorioBovinos`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `SELECT` | `—` | `'SELECT b.id, b.identificacao, b.marca, b.sexo, b.raca, b.da` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id, bovino_id` | `não anotado` |  |
| + `exigir` | `fazenda_id, bovino_id` | `não anotado` |  |
| + `por_identificacao` | `fazenda_id, identificacao` | `não anotado` |  |
| + `identificacao_em_uso` | `fazenda_id, identificacao, ignorar_id = None` | `bool` |  |
| + `listar` | `fazenda_id, filtros: dict \| None = None, limite = 5000, deslocamento = 0` | `não anotado` |  |
| + `contar` | `fazenda_id, filtros: dict \| None = None` | `int` |  |
| - `_filtros` | `fazenda_id, filtros: dict \| None` | `não anotado` | @staticmethod |
| + `inserir` | `fazenda_id, usuario_id, dados: dict` | `str` |  |
| + `atualizar` | `fazenda_id, bovino_id, usuario_id, campos: dict` | `não anotado` |  |
| + `inativar` | `fazenda_id, bovino_id, usuario_id, motivo` | `não anotado` |  |
| + `reativar` | `fazenda_id, bovino_id, usuario_id` | `não anotado` |  |

#### Classe `RepositorioMovimentacoes`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `SELECT` | `—` | `'SELECT m.id, m.bovino_id, b.identificacao AS bovino_identif` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `inserir` | `fazenda_id, dados: dict` | `str` |  |
| + `obter` | `fazenda_id, mov_id` | `não anotado` |  |
| + `ultima_do_bovino` | `bovino_id` | `não anotado` |  |
| + `ja_estornada` | `mov_id` | `bool` |  |
| + `listar` | `fazenda_id, filtros: dict \| None = None, limite = 1000` | `não anotado` |  |

#### Classe `RepositorioRetificacoes`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `inserir` | `fazenda_id, dados: dict` | `str` |  |
| + `listar` | `fazenda_id, bovino_id` | `não anotado` |  |

#### Classe `RepositorioTiposVacina`

- herda de `RepositorioCadastro`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `tabela` | `—` | `'tipos_vacina'` | de classe |
| + `rotulo` | `—` | `'Tipo de vacina'` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `por_nome_ativo` | `fazenda_id, nome` | `não anotado` |  |

#### Classe `RepositorioMedicamentos`

- herda de `RepositorioCadastro`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `tabela` | `—` | `'medicamentos'` | de classe |
| + `rotulo` | `—` | `'Medicamento'` | de classe |

#### Classe `RepositorioVacinacoes`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `SELECT` | `—` | `"SELECT v.id, v.bovino_id, b.identificacao AS bovino_identif` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id, vac_id` | `não anotado` |  |
| + `exigir` | `fazenda_id, vac_id` | `não anotado` |  |
| + `pendente` | `bovino_id, tipo_id` | `não anotado` |  |
| + `datas_aplicadas` | `bovino_id, tipo_id` | `list[str]` |  |
| + `pendentes_do_bovino` | `bovino_id` | `list[str]` |  |
| + `inserir` | `fazenda_id, dados: dict` | `str` |  |
| + `atualizar` | `vac_id, usuario_id, campos: dict` | `não anotado` |  |
| + `listar` | `fazenda_id, filtros: dict \| None = None, limite = 5000` | `não anotado` |  |

#### Classe `RepositorioManejos`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `SELECT` | `—` | `'SELECT m.id, m.bovino_id, b.identificacao AS bovino_identif` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id, manejo_id` | `não anotado` |  |
| + `inserir` | `fazenda_id, dados: dict` | `str` |  |
| + `anular` | `manejo_id, usuario_id, motivo` | `não anotado` |  |
| + `listar` | `fazenda_id, filtros: dict \| None = None, limite = 5000` | `não anotado` |  |

#### Classe `RepositorioAtividades`

- herda de `Repositorio`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `SELECT` | `—` | `'SELECT a.id, a.descricao, a.responsavel_id, coalesce(u.emai` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `obter` | `fazenda_id, atividade_id` | `não anotado` |  |
| + `inserir` | `fazenda_id, dados: dict` | `str` |  |
| + `atualizar` | `atividade_id, usuario_id, campos: dict` | `não anotado` |  |
| + `listar` | `fazenda_id, responsavel_id = None, limite = 5000, status = None` | `não anotado` |  |

#### Classe `RepositorioHistorico`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `listar` | `fazenda_id, bovino_id = None, limite = 1000` | `não anotado` |  |

#### Classe `RepositorioAuditoria`

- herda de `Repositorio`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `registrar` | `acao, entidade, registro_id, fazenda_id = None, usuario_id = None, ip = None, dados = None` | `não anotado` |  |
| + `falhas_login` | `desde, email = None, ip = None` | `int` |  |
| + `listar` | `fazenda_id, filtros: dict \| None = None, limite = 1000` | `não anotado` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_colunas_seguras` | `colunas` | `None` |


## Modelos, validação e utilitários


### Módulo `gestao/modelos.py`

_Modelos de domínio compartilhados: contexto do usuário autenticado e vocabulários._

#### Classe `Contexto`

- decoradores: `@dataclass(frozen=True)`
- Usuário autenticado na requisição atual.

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `usuario_id` | `str` |  | de instância (dataclass) |
| + `fazenda_id` | `str` |  | de instância (dataclass) |
| + `fazenda_nome` | `str` |  | de instância (dataclass) |
| + `fazenda_ativa` | `bool` |  | de instância (dataclass) |
| + `nome` | `str` |  | de instância (dataclass) |
| + `email` | `str` |  | de instância (dataclass) |
| + `perfil` | `str` |  | de instância (dataclass) |
| + `permissoes` | `frozenset` | `field(default_factory=frozenset)` | de instância (dataclass) |
| + `funcionario_id` | `str \| None` | `None` | de instância (dataclass) |
| + `token_hash` | `str \| None` | `None` | de instância (dataclass) |
| + `ip` | `str \| None` | `None` | de instância (dataclass) |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `gerente` | `—` | `bool` | @property |
| + `pode` | `permissao: str` | `bool` |  |
| + `exigir` | `*permissoes: str` | `None` |  |
| + `exigir_algum` | `*permissoes: str` | `None` |  |
| + `exigir_fazenda_ativa` | `—` | `None` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| + `booleanos` | `registro: dict \| None, *campos: str` | `dict \| None` |


### Módulo `gestao/validacao.py`

_Validação de entrada: somente campos declarados são aceitos._

#### Classe `Campo`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `rotulo` | `str` | `rotulo` | de instância |
| + `obrigatorio` | `bool` | `obrigatorio` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo: str, obrigatorio: bool = False` | `não anotado` | construtor |
| + `erro` | `texto: str` | `ErroValidacao` |  |
| + `limpar` | `valor` | `não anotado` | Retorna o valor normalizado, ou None se vazio. |

#### Classe `Texto`

- herda de `Campo`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo, obrigatorio = False, maximo = 200, minimo = 1, multilinha = False` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Email`

- herda de `Texto`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo = 'E-mail', obrigatorio = False` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Senha`

- herda de `Campo`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo = 'Senha', obrigatorio = True, minimo = 8, maximo = 128` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Escolha`

- herda de `Campo`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `opcoes` | `—` | `list(opcoes)` | de instância |
| - `_mapa` | `—` | `{o.casefold(): o for o in self.opcoes}` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo, opcoes, obrigatorio = False` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Data`

- herda de `Campo`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo, obrigatorio = False, nao_futura = False, nao_passada = False, minimo = date(1900, 1, 1)` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Decimal`

- herda de `Campo`
- Número positivo com casas decimais. Aceita 320.5, '320.5' e '320,5'.

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| - `_re` | `—` | `re.compile('^\\d{1,9}([.,]\\d{1,%d})?$' % casas)` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo, obrigatorio = False, maximo = 100000.0, casas = 2` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Inteiro`

- herda de `Campo`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo, obrigatorio = False, minimo = 0, maximo = 1000000` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Booleano`

- herda de `Campo`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `ListaIds`

- herda de `Campo`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `maximo` | `—` | `maximo` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `rotulo, obrigatorio = True, maximo = 500` | `não anotado` | construtor |
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Mapa`

- herda de `Campo`
- Objeto {chave: booleano} (ex.: permissões).

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `limpar` | `valor` | `não anotado` |  |

#### Classe `Esquema`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `campos` | `dict[str, Campo]` | `campos` | de instância |
| + `proibidos` | `—` | `proibidos or {}` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `campos: dict[str, Campo], proibidos: dict[str, str] \| None = None` | `não anotado` | construtor |
| + `validar` | `dados, parcial: bool = False` | `dict` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| - `_sem_controle` | `s: str, multilinha: bool` | `bool` |


### Módulo `gestao/erros.py`

_Exceções da aplicação e tradução de erros do SQLite (mensagens em pt-BR)._

#### Classe `ErroAplicacao`

- herda de `Exception`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `400` | de classe |
| + `mensagem` | `str` | `mensagem` | de instância |
| + `detalhes` | `—` | `detalhes` | de instância |
| + `status` | `int \| None` | `status` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `mensagem: str, status: int \| None = None, detalhes = None` | `não anotado` | construtor |

#### Classe `ErroValidacao`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `400` | de classe |

#### Classe `ErroAutenticacao`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `401` | de classe |

#### Classe `ErroPermissao`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `403` | de classe |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `mensagem: str = 'Você não tem permissão para realizar esta operação'` | `não anotado` | construtor |

#### Classe `ErroNaoEncontrado`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `404` | de classe |

#### Classe `ErroMetodo`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `405` | de classe |

#### Classe `ErroConflito`

- herda de `ErroAplicacao`
- Regra de negócio violada (estado atual não permite a operação).

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `409` | de classe |

#### Classe `ErroCorpoGrande`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `413` | de classe |

#### Classe `ErroTipoConteudo`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `415` | de classe |

#### Classe `ErroMuitasTentativas`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `429` | de classe |
| + `tentar_apos_segundos` | `int` | `tentar_apos_segundos` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `mensagem: str, tentar_apos_segundos: int` | `não anotado` | construtor |

#### Classe `ErroServicoExterno`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `502` | de classe |

#### Classe `ErroIndisponivel`

- herda de `ErroAplicacao`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `status` | `—` | `503` | de classe |

#### Classe `ErroConfiguracao`

- herda de `Exception`
- Falha na inicialização (ex.: banco em formato inesperado).

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| + `traduzir_erro_banco` | `exc: sqlite3.Error` | `ErroAplicacao \| None` |


### Módulo `gestao/seguranca.py`

_Senhas (PBKDF2-SHA256), tokens de sessão e identificadores._

#### Classe `GerenciadorSenhas`

- Gera 'pbkdf2_sha256:<iterações>:<salt>:<hash>' e aceita também o formato da V3.

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `iteracoes` | `int` | `iteracoes` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `iteracoes: int = ITERACOES_V3` | `não anotado` | construtor |
| - `_calcular` | `senha: str, salt_hex: str, iteracoes: int` | `str` | @staticmethod |
| + `gerar` | `senha: str` | `str` |  |
| + `verificar` | `senha: str, armazenado: str \| None` | `bool` |  |
| + `simular_verificacao` | `senha: str` | `None` | Gasta o mesmo tempo de uma verificação real (e-mail inexistente). |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| + `novo_id` | `—` | `str` |
| + `novo_token` | `—` | `str` |
| + `novo_codigo_convite` | `—` | `str` |
| + `resumo` | `valor: str` | `str` |


### Módulo `gestao/email.py`

_Envio de e-mail (convites). Executado sempre fora de transações do banco._

#### Classe `EnviadorEmail`

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `enviar` | `destinatario: str, assunto: str, corpo: str` | `None` |  |

#### Classe `EnviadorSMTP`

- herda de `EnviadorEmail`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `config` | `Configuracao` | `config` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `config: Configuracao` | `não anotado` | construtor |
| + `enviar` | `destinatario, assunto, corpo` | `não anotado` |  |

#### Classe `EnviadorMemoria`

- herda de `EnviadorEmail`
- Usado nos testes: guarda as mensagens em vez de enviá-las.

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `mensagens` | `list[dict]` | `[]` | de instância |
| + `falhar` | `bool` | `falhar` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `falhar: bool = False` | `não anotado` | construtor |
| + `enviar` | `destinatario, assunto, corpo` | `não anotado` |  |

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| + `criar_enviador` | `config: Configuracao` | `EnviadorEmail \| None` |


### Módulo `gestao/tempo.py`

_Datas no fuso de Brasília (UTC-3, sem horário de verão desde 2019)._

Funções do módulo:

| Função | Parâmetros | Retorno |
|---|---|---|
| + `hoje` | `—` | `date` |
| + `agora_utc` | `—` | `str` |
| + `utc_daqui` | `horas: float = 0, minutos: float = 0` | `str` |
| + `para_horario_local` | `instante: str \| None` | `str` |
| + `idade_em_meses` | `nascimento: date, referencia: date` | `int` |
| + `formatar_data` | `d: date \| str \| None` | `str` |


## Banco de dados


### Módulo `gestao/banco.py`

_Conexão com o SQLite, criação do schema e controle de transações._

#### Classe `BancoDados`

| Atributo | Tipo | Valor / origem | Escopo |
|---|---|---|---|
| + `caminho` | `—` | `Path(caminho)` | de instância |
| - `_local` | `—` | `threading.local()` | de instância |

| Método | Parâmetros | Retorno | Observação |
|---|---|---|---|
| + `__init__` | `caminho: Path \| str` | `não anotado` | construtor |
| + `conectar` | `—` | `sqlite3.Connection` |  |
| + `transacao` | `—` | `não anotado` | @contextmanager; Transação de escrita (reentrante na mesma thread). |
| + `leitura` | `—` | `não anotado` | @contextmanager; Leitura com visão consistente (ou reaproveita a transação aberta). |
| + `inicializar` | `—` | `str` | Cria o schema num banco vazio ou valida um banco V4 existente. |

