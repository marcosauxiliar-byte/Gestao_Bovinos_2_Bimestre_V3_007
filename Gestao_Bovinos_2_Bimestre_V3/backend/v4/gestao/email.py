"""Envio de e-mail (convites). Executado sempre fora de transações do banco."""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

from .config import Configuracao


class EnviadorEmail:
    def enviar(self, destinatario: str, assunto: str, corpo: str) -> None:
        raise NotImplementedError


class EnviadorSMTP(EnviadorEmail):
    def __init__(self, config: Configuracao):
        self.config = config

    def enviar(self, destinatario, assunto, corpo):
        c = self.config
        msg = EmailMessage()
        msg['From'] = c.smtp_remetente
        msg['To'] = destinatario
        msg['Subject'] = assunto
        msg.set_content(corpo)
        with smtplib.SMTP_SSL(c.smtp_host, c.smtp_porta, context=ssl.create_default_context(), timeout=15) as s:
            if c.smtp_usuario:
                s.login(c.smtp_usuario, c.smtp_senha or '')
            s.send_message(msg)


class EnviadorMemoria(EnviadorEmail):
    """Usado nos testes: guarda as mensagens em vez de enviá-las."""

    def __init__(self, falhar: bool = False):
        self.mensagens: list[dict] = []
        self.falhar = falhar

    def enviar(self, destinatario, assunto, corpo):
        if self.falhar:
            raise OSError('falha simulada de envio')
        self.mensagens.append({'para': destinatario, 'assunto': assunto, 'corpo': corpo})


def criar_enviador(config: Configuracao) -> EnviadorEmail | None:
    if config.smtp_host and config.smtp_remetente:
        return EnviadorSMTP(config)
    return None
