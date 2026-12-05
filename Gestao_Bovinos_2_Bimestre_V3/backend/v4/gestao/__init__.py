"""Backend da Gestão de Bovinos V4.

Camadas (de fora para dentro):
  servidor_http  -> recebe HTTP, aplica limites e cabeçalhos de segurança
  aplicacao      -> roteamento, autenticação, autorização e tratamento de erros
  controladores  -> API V4 (REST)       compat_v3 -> adaptador da API da V3
  servicos       -> regras de negócio e transações
  repositorios   -> SQL
  banco          -> conexão SQLite, schema e transações
"""

VERSAO = '4.0.0-etapa3'
