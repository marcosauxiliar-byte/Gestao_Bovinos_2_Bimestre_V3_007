"""Composição da aplicação: serviços, rotas, autenticação e tratamento de erros."""
from __future__ import annotations

import logging
import sqlite3

from . import compat_v3, controladores
from .banco import BancoDados
from .config import Configuracao
from .email import EnviadorEmail, criar_enviador
from .erros import ErroAplicacao, ErroMuitasTentativas, traduzir_erro_banco
from .rotas import Requisicao, Resposta, Roteador
from .seguranca import GerenciadorSenhas
from .servicos.atividades import ServicoAtividades
from .servicos.autenticacao import ServicoAutenticacao
from .servicos.consultas import ServicoConsultas
from .servicos.equipe import ServicoEquipe
from .servicos.notificacoes import ServicoNotificacoes
from .servicos.pastos import ServicoMovimentacoes, ServicoPastos
from .servicos.rebanho import ServicoBovinos
from .servicos.sanidade import (ServicoManejos, ServicoMedicamentos, ServicoTiposVacina, ServicoVacinacoes)

log = logging.getLogger('gestao')

_AUSENTE = object()


class Aplicacao:
    def __init__(self, config: Configuracao, enviador: EnviadorEmail | None | object = _AUSENTE):
        self.config = config
        self.banco = BancoDados(config.caminho_banco)
        self.banco.inicializar()
        self.senhas = GerenciadorSenhas(config.pbkdf2_iteracoes)
        enviador = criar_enviador(config) if enviador is _AUSENTE else enviador

        self.autenticacao = ServicoAutenticacao(self.banco, config, self.senhas)
        self.equipe = ServicoEquipe(self.banco, config, enviador)
        self.bovinos = ServicoBovinos(self.banco)
        self.pastos = ServicoPastos(self.banco)
        self.movimentacoes = ServicoMovimentacoes(self.banco)
        self.tipos_vacina = ServicoTiposVacina(self.banco)
        self.vacinacoes = ServicoVacinacoes(self.banco)
        self.medicamentos = ServicoMedicamentos(self.banco)
        self.manejos = ServicoManejos(self.banco)
        self.atividades = ServicoAtividades(self.banco)
        self.consultas = ServicoConsultas(self.banco)
        self.notificacoes = ServicoNotificacoes(self.banco, config.notificacoes_intervalo_segundos)

        self.roteador = Roteador()
        controladores.registrar(self.roteador, self)
        compat_v3.registrar(self.roteador, self)

    def processar(self, req: Requisicao) -> Resposta:
        try:
            rota, params = self.roteador.resolver(req.metodo, req.caminho)
            ctx = self.autenticacao.autenticar(req.token, req.ip) if rota.autenticada else None
            resultado = rota.acao(req, ctx, **params) if rota.autenticada else rota.acao(req, **params)
            if isinstance(resultado, Resposta):
                return resultado
            return Resposta(200, resultado if resultado is not None else {})
        except ErroAplicacao as exc:
            return self._erro(exc)
        except sqlite3.Error as exc:
            traduzido = traduzir_erro_banco(exc)
            if traduzido is not None:
                return self._erro(traduzido)
            log.exception('Erro de banco não tratado em %s %s', req.metodo, req.caminho)
            return Resposta(500, {'error': 'Erro interno do servidor'})
        except Exception:  # noqa: BLE001 — nunca expor detalhes internos ao cliente
            log.exception('Erro não tratado em %s %s', req.metodo, req.caminho)
            return Resposta(500, {'error': 'Erro interno do servidor'})

    @staticmethod
    def _erro(exc: ErroAplicacao) -> Resposta:
        corpo = {'error': exc.mensagem}
        if exc.detalhes:
            corpo['detalhes'] = exc.detalhes
        cabecalhos = {}
        if isinstance(exc, ErroMuitasTentativas):
            cabecalhos['Retry-After'] = str(exc.tentar_apos_segundos)
        return Resposta(exc.status, corpo, cabecalhos)
