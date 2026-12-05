"""Validação de entrada: somente campos declarados são aceitos.

Cada operação (criação, edição, inativação, movimentação...) tem o seu próprio
Esquema. Campos não declarados são recusados ("Campo não permitido"), o que
impede gravação de campos arbitrários e sobrescrita indevida de registros.
"""
from __future__ import annotations

import re
from datetime import date

from . import tempo
from .erros import ErroValidacao

_RE_DATA = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_RE_EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def _sem_controle(s: str, multilinha: bool) -> bool:
    permitidos = '\n\t' if multilinha else ''
    return not any(ord(c) < 32 and c not in permitidos for c in s)


class Campo:
    def __init__(self, rotulo: str, obrigatorio: bool = False):
        self.rotulo = rotulo
        self.obrigatorio = obrigatorio

    def erro(self, texto: str) -> ErroValidacao:
        return ErroValidacao(f'{self.rotulo}: {texto}')

    def limpar(self, valor):
        """Retorna o valor normalizado, ou None se vazio."""
        raise NotImplementedError


class Texto(Campo):
    def __init__(self, rotulo, obrigatorio=False, maximo=200, minimo=1, multilinha=False):
        super().__init__(rotulo, obrigatorio)
        self.maximo, self.minimo, self.multilinha = maximo, minimo, multilinha

    def limpar(self, valor):
        if valor is None:
            return None
        if isinstance(valor, bool) or not isinstance(valor, (str, int, float)):
            raise self.erro('valor inválido')
        s = str(valor).strip()
        if not self.multilinha:
            s = ' '.join(s.split())
        if not s:
            return None
        if not _sem_controle(s, self.multilinha):
            raise self.erro('contém caracteres não permitidos')
        if len(s) > self.maximo:
            raise self.erro(f'deve ter no máximo {self.maximo} caracteres')
        if len(s) < self.minimo:
            raise self.erro(f'deve ter no mínimo {self.minimo} caracteres')
        return s


class Email(Texto):
    def __init__(self, rotulo='E-mail', obrigatorio=False):
        super().__init__(rotulo, obrigatorio, maximo=254)

    def limpar(self, valor):
        s = super().limpar(valor)
        if s is None:
            return None
        s = s.lower()
        if not _RE_EMAIL.match(s):
            raise self.erro('formato inválido')
        return s


class Senha(Campo):
    def __init__(self, rotulo='Senha', obrigatorio=True, minimo=8, maximo=128):
        super().__init__(rotulo, obrigatorio)
        self.minimo, self.maximo = minimo, maximo

    def limpar(self, valor):
        if valor is None or valor == '':
            return None
        if not isinstance(valor, str):
            raise self.erro('valor inválido')
        if len(valor) < self.minimo:
            raise self.erro(f'deve ter no mínimo {self.minimo} caracteres')
        if len(valor) > self.maximo:
            raise self.erro(f'deve ter no máximo {self.maximo} caracteres')
        return valor


class Escolha(Campo):
    def __init__(self, rotulo, opcoes, obrigatorio=False):
        super().__init__(rotulo, obrigatorio)
        self.opcoes = list(opcoes)
        self._mapa = {o.casefold(): o for o in self.opcoes}

    def limpar(self, valor):
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            return None
        if not isinstance(valor, str) or valor.strip().casefold() not in self._mapa:
            raise self.erro('valor inválido; use ' + ', '.join(self.opcoes))
        return self._mapa[valor.strip().casefold()]


class Data(Campo):
    def __init__(self, rotulo, obrigatorio=False, nao_futura=False, nao_passada=False, minimo=date(1900, 1, 1)):
        super().__init__(rotulo, obrigatorio)
        self.nao_futura, self.nao_passada, self.minimo = nao_futura, nao_passada, minimo

    def limpar(self, valor):
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            return None
        if not isinstance(valor, str) or not _RE_DATA.match(valor.strip()):
            raise self.erro('use o formato AAAA-MM-DD')
        try:
            d = date.fromisoformat(valor.strip())
        except ValueError:
            raise self.erro('data inexistente')
        if d < self.minimo:
            raise self.erro('data muito antiga')
        if self.nao_futura and d > tempo.hoje():
            raise self.erro('não pode ser posterior à data atual')
        if self.nao_passada and d < tempo.hoje():
            raise self.erro('não pode ser anterior à data atual')
        return d.isoformat()


class Decimal(Campo):
    """Número positivo com casas decimais. Aceita 320.5, '320.5' e '320,5'."""

    def __init__(self, rotulo, obrigatorio=False, maximo=100000.0, casas=2):
        super().__init__(rotulo, obrigatorio)
        self.maximo, self.casas = maximo, casas
        self._re = re.compile(r'^\d{1,9}([.,]\d{1,%d})?$' % casas)

    def limpar(self, valor):
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            return None
        if isinstance(valor, bool):
            raise self.erro('valor inválido')
        if isinstance(valor, (int, float)):
            numero = float(valor)
            if numero != numero or numero in (float('inf'), float('-inf')):
                raise self.erro('valor inválido')
            if round(numero, self.casas) != numero:
                raise self.erro(f'use no máximo {self.casas} casas decimais')
        elif isinstance(valor, str) and self._re.match(valor.strip()):
            numero = float(valor.strip().replace(',', '.'))
        else:
            raise self.erro(f'informe um número positivo (até {self.casas} casas decimais)')
        if numero <= 0:
            raise self.erro('deve ser maior que zero')
        if numero > self.maximo:
            raise self.erro(f'deve ser no máximo {self.maximo:g}')
        return round(numero, self.casas)


class Inteiro(Campo):
    def __init__(self, rotulo, obrigatorio=False, minimo=0, maximo=1_000_000):
        super().__init__(rotulo, obrigatorio)
        self.minimo, self.maximo = minimo, maximo

    def limpar(self, valor):
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            return None
        if isinstance(valor, bool):
            raise self.erro('valor inválido')
        if isinstance(valor, float) and valor.is_integer():
            valor = int(valor)
        if isinstance(valor, str) and re.fullmatch(r'-?\d{1,9}', valor.strip()):
            valor = int(valor.strip())
        if not isinstance(valor, int):
            raise self.erro('informe um número inteiro')
        if not self.minimo <= valor <= self.maximo:
            raise self.erro(f'deve estar entre {self.minimo} e {self.maximo}')
        return valor


class Booleano(Campo):
    def limpar(self, valor):
        if valor is None:
            return None
        if valor in (True, 1, 'true', '1'):
            return 1
        if valor in (False, 0, 'false', '0'):
            return 0
        raise self.erro('use verdadeiro ou falso')


class ListaIds(Campo):
    def __init__(self, rotulo, obrigatorio=True, maximo=500):
        super().__init__(rotulo, obrigatorio)
        self.maximo = maximo

    def limpar(self, valor):
        if valor is None:
            return None
        if not isinstance(valor, list):
            raise self.erro('informe uma lista')
        if not valor:
            return None
        if len(valor) > self.maximo:
            raise self.erro(f'no máximo {self.maximo} itens por operação')
        itens = []
        for item in valor:
            if not isinstance(item, (str, int)) or isinstance(item, bool) or not str(item).strip() or len(str(item)) > 64:
                raise self.erro('item inválido')
            itens.append(str(item).strip())
        if len(set(itens)) != len(itens):
            raise self.erro('a seleção contém itens repetidos')
        return itens


class Mapa(Campo):
    """Objeto {chave: booleano} (ex.: permissões)."""

    def limpar(self, valor):
        if valor is None:
            return None
        if not isinstance(valor, dict) or len(valor) > 100:
            raise self.erro('informe um objeto')
        saida = {}
        for k, v in valor.items():
            if not isinstance(k, str) or not isinstance(v, bool):
                raise self.erro('use pares "código": verdadeiro/falso')
            saida[k] = v
        return saida or None


class Esquema:
    def __init__(self, campos: dict[str, Campo], proibidos: dict[str, str] | None = None):
        self.campos = campos
        self.proibidos = proibidos or {}

    def validar(self, dados, parcial: bool = False) -> dict:
        if dados is None:
            dados = {}
        if not isinstance(dados, dict):
            raise ErroValidacao('O corpo da requisição deve ser um objeto JSON')
        for chave in dados:
            if chave in self.proibidos:
                raise ErroValidacao(self.proibidos[chave])
            if chave not in self.campos:
                raise ErroValidacao(f'Campo não permitido nesta operação: {chave}')
        saida = {}
        for nome, campo in self.campos.items():
            if nome in dados:
                valor = campo.limpar(dados[nome])
                if valor is None and campo.obrigatorio:
                    raise ErroValidacao(f'Informe o campo "{campo.rotulo}"')
                saida[nome] = valor
            elif campo.obrigatorio and not parcial:
                raise ErroValidacao(f'Informe o campo "{campo.rotulo}"')
        if parcial and not saida:
            raise ErroValidacao('Nenhum campo informado para alteração')
        return saida


MOTIVO = Esquema({'motivo': Texto('Motivo', obrigatorio=True, minimo=3, maximo=300)})
VAZIO = Esquema({})
