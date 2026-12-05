"""Configuração lida do ambiente (sem valores secretos no código)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[3]


def _inteiro(env, nome, padrao, minimo=1):
    bruto = env.get(nome)
    if bruto in (None, ''):
        return padrao
    try:
        valor = int(bruto)
    except ValueError:
        raise SystemExit(f'Configuração inválida: {nome} deve ser um número inteiro')
    if valor < minimo:
        raise SystemExit(f'Configuração inválida: {nome} deve ser maior ou igual a {minimo}')
    return valor


@dataclass(frozen=True)
class Configuracao:
    caminho_banco: Path
    host: str = '127.0.0.1'
    porta: int = 8000
    diretorio_frontend: Path = RAIZ_PROJETO / 'frontend' / 'dist'
    pbkdf2_iteracoes: int = 600_000
    sessao_horas: int = 24
    convite_horas: int = 48
    tamanho_maximo_corpo: int = 64 * 1024
    login_max_falhas_email: int = 5
    login_max_falhas_ip: int = 30
    login_janela_minutos: int = 15
    smtp_host: str | None = None
    smtp_porta: int = 465
    smtp_usuario: str | None = None
    smtp_senha: str | None = None
    smtp_remetente: str | None = None
    url_publica: str = ''
    notificacoes_intervalo_segundos: int = 15   # recálculo das pendências (por fazenda)
    confiar_proxy: bool = False                 # usar X-Forwarded-For (atrás de proxy HTTPS confiável)

    @classmethod
    def do_ambiente(cls, env=None) -> 'Configuracao':
        env = os.environ if env is None else env
        return cls(
            caminho_banco=Path(env.get('GB_DB_PATH') or RAIZ_PROJETO / 'dados_v4.sqlite3'),
            host=env.get('HOST') or '127.0.0.1',
            porta=_inteiro(env, 'PORT', 8000, minimo=0),
            diretorio_frontend=Path(env.get('GB_FRONTEND_DIST') or RAIZ_PROJETO / 'frontend' / 'dist'),
            pbkdf2_iteracoes=_inteiro(env, 'GB_PBKDF2_ITERACOES', 600_000, minimo=100_000),
            sessao_horas=_inteiro(env, 'GB_SESSAO_HORAS', 24),
            convite_horas=_inteiro(env, 'GB_CONVITE_HORAS', 48),
            tamanho_maximo_corpo=_inteiro(env, 'GB_TAMANHO_MAXIMO_CORPO', 64 * 1024, minimo=1024),
            login_max_falhas_email=_inteiro(env, 'GB_LOGIN_MAX_FALHAS_EMAIL', 5),
            login_max_falhas_ip=_inteiro(env, 'GB_LOGIN_MAX_FALHAS_IP', 30),
            login_janela_minutos=_inteiro(env, 'GB_LOGIN_JANELA_MINUTOS', 15),
            smtp_host=env.get('SMTP_HOST') or None,
            smtp_porta=_inteiro(env, 'SMTP_PORT', 465),
            smtp_usuario=env.get('SMTP_USER') or None,
            smtp_senha=env.get('SMTP_PASSWORD') or None,
            smtp_remetente=env.get('SMTP_FROM') or None,
            url_publica=env.get('PUBLIC_URL', ''),
            notificacoes_intervalo_segundos=_inteiro(env, 'GB_NOTIFICACOES_INTERVALO', 15, minimo=0),
            confiar_proxy=(env.get('GB_CONFIAR_PROXY', '').strip().lower() in ('1', 'true', 'sim', 'yes')),
        )
