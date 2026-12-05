from __future__ import annotations

from ..banco import BancoDados
from ..modelos import Contexto


class Servico:
    def __init__(self, banco: BancoDados):
        self.banco = banco

    @staticmethod
    def _escrita(ctx: Contexto, *permissoes: str) -> None:
        """Pré-condições de toda escrita: permissão e fazenda ativa."""
        ctx.exigir(*permissoes)
        ctx.exigir_fazenda_ativa()
