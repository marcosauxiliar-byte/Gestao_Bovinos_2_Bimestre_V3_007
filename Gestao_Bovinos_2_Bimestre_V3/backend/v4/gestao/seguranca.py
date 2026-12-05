"""Senhas (PBKDF2-SHA256), tokens de sessão e identificadores."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid

ITERACOES_V3 = 600_000          # formato legado 'salt:hash' (contas migradas da V3)
PREFIXO = 'pbkdf2_sha256'
_MAX_ITERACOES = 5_000_000


def novo_id() -> str:
    return uuid.uuid4().hex


def novo_token() -> str:
    return secrets.token_urlsafe(32)


def novo_codigo_convite() -> str:
    return secrets.token_urlsafe(12)


def resumo(valor: str) -> str:
    """SHA-256 hex. Tokens e códigos de convite nunca são gravados em claro."""
    return hashlib.sha256(valor.encode()).hexdigest()


class GerenciadorSenhas:
    """Gera 'pbkdf2_sha256:<iterações>:<salt>:<hash>' e aceita também o formato da V3."""

    def __init__(self, iteracoes: int = ITERACOES_V3):
        self.iteracoes = iteracoes

    @staticmethod
    def _calcular(senha: str, salt_hex: str, iteracoes: int) -> str:
        return hashlib.pbkdf2_hmac('sha256', senha.encode(), bytes.fromhex(salt_hex), iteracoes).hex()

    def gerar(self, senha: str) -> str:
        salt = secrets.token_hex(16)
        return f'{PREFIXO}:{self.iteracoes}:{salt}:{self._calcular(senha, salt, self.iteracoes)}'

    def verificar(self, senha: str, armazenado: str | None) -> bool:
        partes = (armazenado or '').split(':')
        try:
            if len(partes) == 2:
                iteracoes, salt, esperado = ITERACOES_V3, partes[0], partes[1]
            elif len(partes) == 4 and partes[0] == PREFIXO:
                iteracoes, salt, esperado = int(partes[1]), partes[2], partes[3]
            else:
                return False
            if not 1 <= iteracoes <= _MAX_ITERACOES:
                return False
            return hmac.compare_digest(self._calcular(senha, salt, iteracoes), esperado)
        except ValueError:
            return False

    def simular_verificacao(self, senha: str) -> None:
        """Gasta o mesmo tempo de uma verificação real (e-mail inexistente)."""
        self._calcular(senha, '00' * 16, self.iteracoes)
