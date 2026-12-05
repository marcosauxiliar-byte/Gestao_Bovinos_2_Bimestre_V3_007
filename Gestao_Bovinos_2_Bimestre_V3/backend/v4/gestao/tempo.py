"""Datas no fuso de Brasília (UTC-3, sem horário de verão desde 2019).

O banco usa o mesmo critério: date('now','-3 hours').
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

FUSO_BRASILIA = timezone(timedelta(hours=-3))
FORMATO_UTC = '%Y-%m-%dT%H:%M:%SZ'


def hoje() -> date:
    return datetime.now(FUSO_BRASILIA).date()


def agora_utc() -> str:
    return datetime.now(timezone.utc).strftime(FORMATO_UTC)


def utc_daqui(horas: float = 0, minutos: float = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=horas, minutes=minutos)).strftime(FORMATO_UTC)


def para_horario_local(instante: str | None) -> str:
    """'2026-12-02T18:30:00Z' -> '2026-12-02 15:30'. Valores legados são devolvidos como estão."""
    if not instante:
        return ''
    try:
        dt = datetime.strptime(instante, FORMATO_UTC).replace(tzinfo=timezone.utc)
    except ValueError:
        return instante
    return dt.astimezone(FUSO_BRASILIA).strftime('%Y-%m-%d %H:%M')


def idade_em_meses(nascimento: date, referencia: date) -> int:
    meses = (referencia.year - nascimento.year) * 12 + (referencia.month - nascimento.month)
    if referencia.day < nascimento.day:
        meses -= 1
    return meses


def formatar_data(d: date | str | None) -> str:
    if not d:
        return ''
    if isinstance(d, str):
        d = date.fromisoformat(d)
    return d.strftime('%d/%m/%Y')
