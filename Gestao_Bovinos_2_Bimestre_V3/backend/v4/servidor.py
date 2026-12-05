"""Inicia o backend V4.

    python backend/v4/servidor.py

Variáveis de ambiente principais (todas opcionais):
    GB_DB_PATH   caminho do banco V4 (padrão: dados_v4.sqlite3 na raiz do projeto)
    HOST / PORT  endereço de escuta (padrão: 127.0.0.1:8000)
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, PUBLIC_URL  (convites)

O banco é criado vazio na primeira execução (sem dados fictícios); o primeiro
fazendeiro se cadastra pela tela de login. Um banco da V3 é recusado sem
alteração: use migrar_v3_para_v4.py (somente com autorização).
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gestao import VERSAO  # noqa: E402
from gestao.aplicacao import Aplicacao  # noqa: E402
from gestao.config import Configuracao  # noqa: E402
from gestao.erros import ErroConfiguracao  # noqa: E402
from gestao.servidor_http import criar_servidor  # noqa: E402


def main() -> int:
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    config = Configuracao.do_ambiente()
    try:
        app = Aplicacao(config)
    except ErroConfiguracao as exc:
        logging.getLogger('gestao').error('%s', exc)
        return 2
    servidor = criar_servidor(app)
    host, porta = servidor.server_address[:2]
    logging.getLogger('gestao').info('Gestão de Bovinos %s em http://%s:%s (banco: %s)', VERSAO, host, porta,
                                     config.caminho_banco)
    if app.equipe.enviador is None:
        logging.getLogger('gestao').warning('SMTP não configurado: convites por e-mail ficam indisponíveis')
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
