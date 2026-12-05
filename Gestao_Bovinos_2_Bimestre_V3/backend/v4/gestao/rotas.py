"""Roteamento simples por método + caminho com parâmetros ({id})."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from .erros import ErroMetodo, ErroNaoEncontrado, ErroValidacao
from .validacao import Campo

_RE_PARAM = re.compile(r'\{(\w+)\}')


@dataclass
class Requisicao:
    metodo: str
    caminho: str
    query: dict = field(default_factory=dict)
    corpo: object = None
    token: str | None = None
    ip: str | None = None

    def filtros(self, campos: dict[str, Campo]) -> dict:
        """Valida a query string: só parâmetros declarados são aceitos."""
        saida = {}
        for chave, valor in self.query.items():
            if chave not in campos:
                raise ErroValidacao(f'Parâmetro de consulta não permitido: {chave}')
            convertido = campos[chave].limpar(valor)
            if convertido is not None:
                saida[chave] = convertido
        return saida


@dataclass
class Resposta:
    status: int
    corpo: object
    cabecalhos: dict = field(default_factory=dict)


@dataclass
class Rota:
    metodo: str
    modelo: str
    regex: re.Pattern
    acao: Callable
    autenticada: bool = True


class Roteador:
    def __init__(self):
        self.rotas: list[Rota] = []

    def adicionar(self, metodo: str, modelo: str, acao: Callable, autenticada: bool = True) -> None:
        padrao = '^' + _RE_PARAM.sub(r'(?P<\1>[A-Za-z0-9_\\-]{1,64})', re.escape(modelo).replace(r'\{', '{')
                                     .replace(r'\}', '}')) + '$'
        self.rotas.append(Rota(metodo, modelo, re.compile(padrao), acao, autenticada))

    def resolver(self, metodo: str, caminho: str) -> tuple[Rota, dict]:
        metodos = set()
        for rota in self.rotas:
            m = rota.regex.match(caminho)
            if m:
                if rota.metodo == metodo:
                    return rota, m.groupdict()
                metodos.add(rota.metodo)
        if metodo == 'DELETE':
            raise ErroMetodo('Exclusão definitiva não é permitida. Utilize a inativação, o cancelamento ou a anulação.')
        if metodos:
            raise ErroMetodo('Método não permitido para este endereço')
        raise ErroNaoEncontrado('Endereço da API não encontrado')
