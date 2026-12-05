"""Controladores da API V4 (REST, prefixo /api/v4).

Convenções
  * Listas:    {"itens": [...], "total": n}
  * Criação:   HTTP 201 com o registro criado
  * Erros:     {"error": "mensagem em português"} com o status HTTP adequado
  * Exclusão:  DELETE é sempre recusado (405); use inativar/cancelar/anular/estornar
"""
from __future__ import annotations

from . import VERSAO
from .modelos import CONDICOES, GRUPOS_REBANHO, SEXOS
from .rotas import Requisicao, Resposta, Roteador
from .validacao import Booleano, Escolha, Inteiro, Texto

_ID = Texto('Identificador', maximo=64)
_LIMITE = Inteiro('Limite', minimo=1, maximo=5000)


def _lista(itens: list) -> dict:
    return {'itens': itens, 'total': len(itens)}


def _criado(corpo) -> Resposta:
    return Resposta(201, corpo)


def registrar(r: Roteador, app) -> None:
    auth, equipe, bov, pas, mov = app.autenticacao, app.equipe, app.bovinos, app.pastos, app.movimentacoes
    tv, vac, med, man, atv, con = (app.tipos_vacina, app.vacinacoes, app.medicamentos, app.manejos, app.atividades,
                                   app.consultas)
    notif = app.notificacoes
    V = '/api/v4'

    # ------------------------------------------------------------ público
    r.adicionar('GET', f'{V}/saude', lambda q: {'status': 'ok', 'versao': VERSAO}, autenticada=False)
    r.adicionar('POST', f'{V}/auth/cadastro',
                lambda q: _criado(auth.cadastrar_fazendeiro(q.corpo, q.ip)), autenticada=False)
    r.adicionar('POST', f'{V}/auth/convites/aceitar',
                lambda q: _criado(auth.aceitar_convite(q.corpo, q.ip)), autenticada=False)
    r.adicionar('POST', f'{V}/auth/login', lambda q: auth.login(q.corpo, q.ip), autenticada=False)

    # ------------------------------------------------------------ sessão
    r.adicionar('POST', f'{V}/auth/logout', lambda q, c: auth.logout(c))
    r.adicionar('GET', f'{V}/auth/sessao', lambda q, c: auth.sessao(c))
    r.adicionar('POST', f'{V}/auth/senha', lambda q, c: auth.alterar_senha(c, q.corpo))

    # ------------------------------------------------------------ fazenda e equipe
    r.adicionar('GET', f'{V}/fazenda', lambda q, c: equipe.obter_fazenda(c))
    r.adicionar('PATCH', f'{V}/fazenda', lambda q, c: equipe.alterar_fazenda(c, q.corpo))
    r.adicionar('POST', f'{V}/fazenda/inativar', lambda q, c: equipe.inativar_fazenda(c, q.corpo))
    r.adicionar('POST', f'{V}/fazenda/reativar', lambda q, c: equipe.reativar_fazenda(c, q.corpo))
    r.adicionar('GET', f'{V}/usuarios', lambda q, c: _lista(equipe.listar_usuarios(c)))
    r.adicionar('POST', f'{V}/usuarios/{{id}}/inativar', lambda q, c, id: equipe.inativar_usuario(c, id, q.corpo))
    r.adicionar('POST', f'{V}/usuarios/{{id}}/reativar', lambda q, c, id: equipe.reativar_usuario(c, id, q.corpo))
    r.adicionar('GET', f'{V}/usuarios/{{id}}/permissoes', lambda q, c, id: equipe.permissoes_usuario(c, id))
    r.adicionar('PUT', f'{V}/usuarios/{{id}}/permissoes', lambda q, c, id: equipe.definir_permissoes(c, id, q.corpo))
    r.adicionar('GET', f'{V}/permissoes', lambda q, c: _lista(equipe.catalogo_permissoes(c)))
    r.adicionar('GET', f'{V}/convites', lambda q, c: _lista(equipe.listar_convites(c)))

    # Funcionários (cadastro separado da conta; acesso ao sistema opcional)
    r.adicionar('GET', f'{V}/funcionarios',
                lambda q, c: _lista(equipe.listar_funcionarios(c, **q.filtros({'ativo': Booleano('Ativo')}))))
    r.adicionar('POST', f'{V}/funcionarios', lambda q, c: _criado(equipe.criar_funcionario(c, q.corpo)))
    r.adicionar('GET', f'{V}/funcionarios/{{id}}', lambda q, c, id: equipe.obter_funcionario(c, id))
    r.adicionar('PATCH', f'{V}/funcionarios/{{id}}', lambda q, c, id: equipe.editar_funcionario(c, id, q.corpo))
    r.adicionar('POST', f'{V}/funcionarios/{{id}}/inativar',
                lambda q, c, id: equipe.inativar_funcionario(c, id, q.corpo))
    r.adicionar('POST', f'{V}/funcionarios/{{id}}/reativar',
                lambda q, c, id: equipe.reativar_funcionario(c, id, q.corpo))
    r.adicionar('POST', f'{V}/funcionarios/{{id}}/acesso/conceder',
                lambda q, c, id: equipe.conceder_acesso(c, id, q.corpo))
    r.adicionar('POST', f'{V}/funcionarios/{{id}}/acesso/revogar',
                lambda q, c, id: equipe.revogar_acesso(c, id, q.corpo))
    r.adicionar('POST', f'{V}/funcionarios/{{id}}/convite',
                lambda q, c, id: _criado(equipe.reenviar_convite(c, id, q.corpo)))
    r.adicionar('GET', f'{V}/funcionarios/{{id}}/permissoes',
                lambda q, c, id: equipe.permissoes_funcionario(c, id))
    r.adicionar('PUT', f'{V}/funcionarios/{{id}}/permissoes',
                lambda q, c, id: equipe.definir_permissoes_funcionario(c, id, q.corpo))
    r.adicionar('POST', f'{V}/convites', lambda q, c: _criado(equipe.convidar(c, q.corpo)))
    r.adicionar('POST', f'{V}/convites/{{id}}/cancelar', lambda q, c, id: equipe.cancelar_convite(c, id, q.corpo))

    # ------------------------------------------------------------ bovinos
    filtros_bovinos = {'q': Texto('Pesquisa', maximo=60), 'condicao': Escolha('Condição', CONDICOES),
                       'situacao_alocacao': Escolha('Situação de alocação', ('ALOCADO', 'PENDENTE', 'NAO_SE_APLICA')),
                       'ativo': Booleano('Ativo'), 'pasto_id': _ID, 'sexo': Escolha('Sexo', SEXOS),
                       'grupo': Escolha('Grupo', GRUPOS_REBANHO),
                       'pagina': Inteiro('Página', minimo=1, maximo=100000),
                       'por_pagina': Inteiro('Itens por página', minimo=1, maximo=200)}

    def pesquisar_bovinos(q: Requisicao, c):
        f = q.filtros(filtros_bovinos)
        pagina, por_pagina = f.pop('pagina', 1), f.pop('por_pagina', 50)
        return bov.pesquisar(c, f, pagina, por_pagina)
    r.adicionar('GET', f'{V}/bovinos', pesquisar_bovinos)
    r.adicionar('POST', f'{V}/bovinos', lambda q, c: _criado(bov.criar(c, q.corpo)))
    r.adicionar('GET', f'{V}/bovinos/{{id}}', lambda q, c, id: bov.obter(c, id))
    r.adicionar('PATCH', f'{V}/bovinos/{{id}}', lambda q, c, id: bov.editar(c, id, q.corpo))
    r.adicionar('POST', f'{V}/bovinos/{{id}}/inativar', lambda q, c, id: bov.inativar(c, id, q.corpo))
    r.adicionar('POST', f'{V}/bovinos/{{id}}/reativar', lambda q, c, id: bov.reativar(c, id, q.corpo))
    r.adicionar('POST', f'{V}/bovinos/{{id}}/baixa', lambda q, c, id: bov.registrar_baixa(c, id, q.corpo))
    r.adicionar('POST', f'{V}/bovinos/{{id}}/retificacoes', lambda q, c, id: _criado(bov.retificar(c, id, q.corpo)))
    r.adicionar('GET', f'{V}/bovinos/{{id}}/historico',
                lambda q, c, id: _lista(con.historico(c, bov.obter(c, id)['id'],
                                                      **q.filtros({'limite': _LIMITE}))))

    # ------------------------------------------------------------ pastos e movimentações
    r.adicionar('GET', f'{V}/pastos', lambda q, c: _lista(pas.listar(c, **q.filtros({'ativo': Booleano('Ativo')}))))
    r.adicionar('POST', f'{V}/pastos', lambda q, c: _criado(pas.criar(c, q.corpo)))
    r.adicionar('GET', f'{V}/pastos/{{id}}', lambda q, c, id: pas.obter(c, id))
    r.adicionar('PATCH', f'{V}/pastos/{{id}}', lambda q, c, id: pas.editar(c, id, q.corpo))
    r.adicionar('POST', f'{V}/pastos/{{id}}/inativar', lambda q, c, id: pas.inativar(c, id, q.corpo))
    r.adicionar('POST', f'{V}/pastos/{{id}}/reativar', lambda q, c, id: pas.reativar(c, id, q.corpo))
    filtros_mov = {'bovino_id': _ID, 'pasto_id': _ID, 'lote_id': _ID}
    r.adicionar('GET', f'{V}/movimentacoes', lambda q, c: _lista(mov.listar(c, q.filtros(filtros_mov))))
    r.adicionar('POST', f'{V}/movimentacoes', lambda q, c: _criado(mov.movimentar(c, q.corpo)))
    r.adicionar('POST', f'{V}/movimentacoes/{{id}}/estornar', lambda q, c, id: _criado(mov.estornar(c, id, q.corpo)))

    # ------------------------------------------------------------ cadastros de sanidade
    for prefixo, servico in ((f'{V}/tipos-vacina', tv), (f'{V}/medicamentos', med)):
        _cadastro(r, prefixo, servico)

    # ------------------------------------------------------------ vacinações
    filtros_vac = {'status': Escolha('Status', ('PENDENTE', 'APLICADA', 'CANCELADA', 'ANULADA')),
                   'bovino_id': _ID, 'tipo_vacina_id': _ID}
    r.adicionar('GET', f'{V}/vacinacoes', lambda q, c: _lista(vac.listar(c, q.filtros(filtros_vac))))
    r.adicionar('POST', f'{V}/vacinacoes/agendamentos', lambda q, c: _criado(vac.agendar(c, q.corpo)))
    r.adicionar('POST', f'{V}/vacinacoes/aplicacoes', lambda q, c: _criado(vac.aplicar(c, q.corpo)))
    r.adicionar('POST', f'{V}/vacinacoes/{{id}}/aplicar', lambda q, c, id: vac.aplicar_agendada(c, id, q.corpo))
    r.adicionar('POST', f'{V}/vacinacoes/{{id}}/cancelar', lambda q, c, id: vac.cancelar(c, id, q.corpo))
    r.adicionar('POST', f'{V}/vacinacoes/{{id}}/anular', lambda q, c, id: vac.anular(c, id, q.corpo))
    r.adicionar('POST', f'{V}/vacinacoes/{{id}}/retificar', lambda q, c, id: _criado(vac.retificar(c, id, q.corpo)))

    # ------------------------------------------------------------ manejo e atividades
    filtros_man = {'bovino_id': _ID, 'status': Escolha('Status', ('REGISTRADO', 'ANULADO'))}
    r.adicionar('GET', f'{V}/manejos', lambda q, c: _lista(man.listar(c, q.filtros(filtros_man))))
    r.adicionar('POST', f'{V}/manejos', lambda q, c: _criado(man.registrar(c, q.corpo)))
    r.adicionar('POST', f'{V}/manejos/{{id}}/anular', lambda q, c, id: man.anular(c, id, q.corpo))
    filtros_atv = {'status': Escolha('Status', ('PENDENTE', 'CONCLUIDA', 'CANCELADA'))}
    r.adicionar('GET', f'{V}/atividades', lambda q, c: _lista(atv.listar(c, q.filtros(filtros_atv))))
    r.adicionar('POST', f'{V}/atividades', lambda q, c: _criado(atv.criar(c, q.corpo)))
    r.adicionar('POST', f'{V}/atividades/realizadas', lambda q, c: _criado(atv.registrar_realizada(c, q.corpo)))
    r.adicionar('POST', f'{V}/atividades/{{id}}/concluir', lambda q, c, id: atv.concluir(c, id, q.corpo))
    r.adicionar('POST', f'{V}/atividades/{{id}}/cancelar', lambda q, c, id: atv.cancelar(c, id, q.corpo))

    # ------------------------------------------------------------ consultas e painel
    r.adicionar('GET', f'{V}/historico',
                lambda q, c: _lista(con.historico(c, **q.filtros({'bovino_id': _ID, 'limite': _LIMITE}))))
    filtros_aud = {'entidade': Texto('Entidade', maximo=40), 'registro_id': Texto('Registro', maximo=254),
                   'acao': Texto('Ação', maximo=20), 'usuario_id': _ID}

    def auditoria(q: Requisicao, c):
        f = q.filtros({**filtros_aud, 'limite': _LIMITE})
        limite = f.pop('limite', 1000)
        return _lista(con.auditoria(c, f, limite))
    r.adicionar('GET', f'{V}/auditoria', auditoria)
    r.adicionar('GET', f'{V}/painel/indicadores', lambda q, c: con.indicadores(c))

    # ------------------------------------------------------------ central de notificações
    filtros_notif = {'prioridade': Escolha('Prioridade', ('ALTA', 'MEDIA', 'INFORMATIVA')),
                     'leitura': Escolha('Leitura', ('todas', 'lidas', 'nao_lidas')),
                     'situacao': Escolha('Situação', ('abertas', 'resolvidas', 'todas'))}
    r.adicionar('GET', f'{V}/notificacoes', lambda q, c: notif.listar(c, q.filtros(filtros_notif)))
    r.adicionar('GET', f'{V}/notificacoes/contador', lambda q, c: notif.contador(c))
    r.adicionar('POST', f'{V}/notificacoes/ler-todas', lambda q, c: notif.marcar_todas(c, q.corpo))
    r.adicionar('POST', f'{V}/notificacoes/{{id}}/ler', lambda q, c, id: notif.marcar_lida(c, id, q.corpo))


def _cadastro(r: Roteador, prefixo: str, servico) -> None:
    r.adicionar('GET', prefixo, lambda q, c: _lista(servico.listar(c, **q.filtros({'ativo': Booleano('Ativo')}))))
    r.adicionar('POST', prefixo, lambda q, c: _criado(servico.criar(c, q.corpo)))
    r.adicionar('GET', f'{prefixo}/{{id}}', lambda q, c, id: servico.obter(c, id))
    r.adicionar('PATCH', f'{prefixo}/{{id}}', lambda q, c, id: servico.editar(c, id, q.corpo))
    r.adicionar('POST', f'{prefixo}/{{id}}/inativar', lambda q, c, id: servico.inativar(c, id, q.corpo))
    r.adicionar('POST', f'{prefixo}/{{id}}/reativar', lambda q, c, id: servico.reativar(c, id, q.corpo))
