"""Modelos de domínio compartilhados: contexto do usuário autenticado e vocabulários."""
from __future__ import annotations

from dataclasses import dataclass, field

from .erros import ErroConflito, ErroPermissao

SEXOS = ('Fêmea', 'Macho')
SEXOS_VACINA = ('Fêmea', 'Macho', 'Ambos')
CONDICOES = ('VIVO', 'VENDIDO', 'MORTO')
CONDICOES_BAIXA = ('VENDIDO', 'MORTO')
TIPOS_PASTO = ('Próprio', 'Alugado')
CATEGORIAS_MANEJO = ('Cuidados diários', 'Lactação', 'Reprodução', 'Medicamento', 'Vermífugo', 'Outro')
UNIDADES_DOSE = ('mL', 'mg', 'g', 'UI', 'dose', 'comprimido', 'outro')
TIPOS_VINCULO = ('Proprietário', 'CLT', 'Diarista', 'Temporário', 'Terceirizado', 'Familiar', 'Outro')
GRUPOS_REBANHO = ('rebanho', 'vendidos', 'mortos', 'inativos')

MSG_PASTO_NO_CADASTRO = ('Regra de negócio: o bovino não pode ser vinculado a um pasto no cadastro inicial. '
                         'Ele fica pendente de alocação; use o módulo Movimentação de Pastos.')
MSG_PASTO_NA_EDICAO = ('O pasto do bovino só pode ser alterado pelo módulo de Movimentação de Pastos')
MSG_FAZENDA_INATIVA = 'Fazenda inativa: reative a fazenda para registrar novas operações'


@dataclass(frozen=True)
class Contexto:
    """Usuário autenticado na requisição atual."""
    usuario_id: str
    fazenda_id: str
    fazenda_nome: str
    fazenda_ativa: bool
    nome: str
    email: str
    perfil: str
    permissoes: frozenset = field(default_factory=frozenset)
    funcionario_id: str | None = None
    token_hash: str | None = None
    ip: str | None = None

    @property
    def gerente(self) -> bool:
        return self.perfil == 'gerente'

    def pode(self, permissao: str) -> bool:
        return permissao in self.permissoes

    def exigir(self, *permissoes: str) -> None:
        for p in permissoes:
            if p not in self.permissoes:
                raise ErroPermissao()

    def exigir_algum(self, *permissoes: str) -> None:
        if not any(p in self.permissoes for p in permissoes):
            raise ErroPermissao()

    def exigir_fazenda_ativa(self) -> None:
        if not self.fazenda_ativa:
            raise ErroConflito(MSG_FAZENDA_INATIVA)


def booleanos(registro: dict | None, *campos: str) -> dict | None:
    """Converte colunas 0/1 em true/false para a resposta JSON."""
    if registro is None:
        return None
    for c in campos:
        if c in registro and registro[c] is not None:
            registro[c] = bool(registro[c])
    return registro
