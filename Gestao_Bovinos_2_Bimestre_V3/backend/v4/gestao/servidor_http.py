"""Servidor HTTP (biblioteca padrão): API JSON + arquivos estáticos do frontend.

Proteções: limite e formato do corpo, JSON obrigatório, tempo limite de leitura,
cabeçalhos de segurança, nenhuma informação interna nas respostas de erro.
"""
from __future__ import annotations

import json
import logging
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from .aplicacao import Aplicacao
from .erros import ErroAplicacao, ErroCorpoGrande, ErroTipoConteudo, ErroValidacao
from .rotas import Requisicao, Resposta

log = logging.getLogger('gestao.http')

CABECALHOS_SEGURANCA = {
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'no-referrer',
}


def criar_manipulador(app: Aplicacao):
    diretorio = str(app.config.diretorio_frontend)
    limite = app.config.tamanho_maximo_corpo
    confiar_proxy = app.config.confiar_proxy

    class Manipulador(SimpleHTTPRequestHandler):
        server_version = 'GestaoBovinos'
        sys_version = ''
        timeout = 30                       # evita conexões presas indefinidamente
        protocol_version = 'HTTP/1.1'

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=diretorio, **kwargs)

        # ------------------------------------------------------------ métodos
        def do_GET(self):
            if self._eh_api():
                self._api()
                return
            caminho = urlsplit(self.path).path.lstrip('/')
            if not caminho or not (Path(diretorio) / caminho).is_file():
                self.path = '/index.html'  # SPA: rotas do React voltam para o index
            super().do_GET()

        def do_HEAD(self):
            if self._eh_api():
                self._responder(Resposta(405, {'error': 'Método não permitido'}))
                return
            super().do_HEAD()

        def do_POST(self):
            self._api()

        def do_PUT(self):
            self._api()

        def do_PATCH(self):
            self._api()

        def do_DELETE(self):
            self._api()

        def end_headers(self):
            for nome, valor in CABECALHOS_SEGURANCA.items():
                self.send_header(nome, valor)
            super().end_headers()

        def log_message(self, formato, *args):   # sem query string nem cabeçalhos (tokens)
            log.info('%s %s', self.address_string(), formato % args)

        # ------------------------------------------------------------ API
        def _eh_api(self) -> bool:
            return urlsplit(self.path).path.startswith('/api/')

        def _ler_corpo(self):
            if self.headers.get('Transfer-Encoding'):
                raise ErroValidacao('Envio fragmentado (chunked) não é suportado; informe Content-Length')
            bruto = self.headers.get('Content-Length')
            if self.command in ('GET', 'DELETE') and not bruto:
                return None
            try:
                tamanho = int(bruto or 0)
            except ValueError:
                raise ErroValidacao('Content-Length inválido')
            if tamanho < 0:
                raise ErroValidacao('Content-Length inválido')
            if tamanho > limite:
                raise ErroCorpoGrande(f'Requisição muito grande (máximo de {limite // 1024} KB)')
            if tamanho == 0:
                return {}
            tipo = (self.headers.get('Content-Type') or '').split(';')[0].strip().lower()
            dados = self.rfile.read(tamanho)
            if tipo != 'application/json':
                raise ErroTipoConteudo('Envie os dados em JSON (Content-Type: application/json)')
            try:
                corpo = json.loads(dados.decode('utf-8'))
            except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
                raise ErroValidacao('JSON inválido')
            if not isinstance(corpo, dict):
                raise ErroValidacao('O corpo da requisição deve ser um objeto JSON')
            return corpo

        def _api(self):
            partes = urlsplit(self.path)
            try:
                corpo = self._ler_corpo()
                query = dict(parse_qsl(partes.query, keep_blank_values=False, max_num_fields=20))
            except ErroAplicacao as exc:
                self.close_connection = True       # corpo pode não ter sido lido
                self._responder(Aplicacao._erro(exc))
                return
            except ValueError:
                self._responder(Resposta(400, {'error': 'Parâmetros de consulta inválidos'}))
                return
            autorizacao = self.headers.get('Authorization', '')
            token = autorizacao[7:].strip() if autorizacao[:7].lower() == 'bearer ' else None
            req = Requisicao(metodo=self.command, caminho=partes.path, query=query, corpo=corpo, token=token or None,
                             ip=self._ip_cliente())
            self._responder(app.processar(req))

        def _ip_cliente(self) -> str | None:
            # Atrás de um proxy HTTPS confiável (GB_CONFIAR_PROXY=1) o IP real vem em X-Forwarded-For;
            # sem essa configuração o cabeçalho é ignorado (poderia ser forjado pelo cliente).
            if confiar_proxy:
                encaminhado = (self.headers.get('X-Forwarded-For') or '').split(',')[0].strip()
                if encaminhado and len(encaminhado) <= 64:
                    return encaminhado
            return self.client_address[0] if self.client_address else None

        def _responder(self, resposta: Resposta):
            dados = json.dumps(resposta.corpo, ensure_ascii=False).encode('utf-8')
            self.send_response(resposta.status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(dados)))
            self.send_header('Cache-Control', 'no-store')
            for nome, valor in resposta.cabecalhos.items():
                self.send_header(nome, valor)
            if self.close_connection:
                self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(dados)

    return Manipulador


def criar_servidor(app: Aplicacao, host: str | None = None, porta: int | None = None) -> ThreadingHTTPServer:
    servidor = ThreadingHTTPServer((host if host is not None else app.config.host,
                                    porta if porta is not None else app.config.porta), criar_manipulador(app))
    servidor.daemon_threads = True
    return servidor
