"""Histórico, auditoria e indicadores do painel — sempre dados reais do banco."""
from __future__ import annotations

from datetime import timedelta

from .. import tempo
from ..modelos import Contexto
from ..repositorios import RepositorioAuditoria, RepositorioHistorico
from .base import Servico
from .notificacoes import reforcos

# Definição de cada indicador (exibida no painel para evitar contagens ambíguas).
# Os grupos do rebanho são DISJUNTOS: total = ativos + vendidos + mortos + inativos.
DEFINICOES = {
    'total_cadastrados': 'Todos os bovinos cadastrados, em qualquer situação.',
    'ativos': 'Rebanho atual: cadastro ativo e condição Vivo.',
    'inativos': 'Cadastros inativados (ex.: lançados por engano), em qualquer condição.',
    'vendidos': 'Cadastro ativo com venda registrada.',
    'mortos': 'Cadastro ativo com morte registrada.',
    'machos': 'Machos do rebanho atual (ativos e vivos).',
    'femeas': 'Fêmeas do rebanho atual (ativos e vivos).',
    'alocados': 'Rebanho atual com pasto definido.',
    'pendentes_alocacao': 'Rebanho atual sem pasto (aguardando a primeira alocação).',
    'vacinacoes_pendentes': 'Agendamentos não aplicados de bovinos ativos e vivos (inclui os atrasados).',
    'vacinacoes_atrasadas': 'Agendamentos pendentes com data prevista anterior a hoje.',
    'vacinacoes_aplicadas': 'Aplicações registradas e não anuladas (todo o período).',
    'pastos_total': 'Pastos ativos.',
    'pastos_disponiveis': 'Pastos ativos com ao menos uma vaga.',
    'pastos_lotados': 'Pastos ativos com ocupação igual ou maior que a capacidade.',
    'funcionarios_ativos': 'Funcionários com cadastro ativo (com ou sem acesso ao sistema).',
    'atividades_pendentes': 'Atividades distribuídas e ainda não concluídas nem canceladas.',
}


class ServicoConsultas(Servico):
    def historico(self, ctx: Contexto, bovino_id=None, limite=1000) -> list[dict]:
        if bovino_id:
            ctx.exigir_algum('historico.consultar', 'bovinos.consultar')   # ocorrências da ficha individual
        else:
            ctx.exigir('historico.consultar')
        with self.banco.leitura() as con:
            return RepositorioHistorico(con).listar(ctx.fazenda_id, bovino_id, limite)

    def auditoria(self, ctx: Contexto, filtros: dict, limite=1000) -> list[dict]:
        ctx.exigir('auditoria.consultar')
        with self.banco.leitura() as con:
            return RepositorioAuditoria(con).listar(ctx.fazenda_id, filtros, limite)

    def indicadores(self, ctx: Contexto) -> dict:
        """Indicadores do painel (leitura única e consistente). Cada seção só é
        devolvida a quem tem permissão de consultar o módulo correspondente."""
        ctx.exigir('painel.consultar')
        hoje = tempo.hoje()
        h, h7, h30, m30 = (hoje.isoformat(), (hoje + timedelta(days=7)).isoformat(),
                           (hoje + timedelta(days=30)).isoformat(), (hoje - timedelta(days=30)).isoformat())
        f = ctx.fazenda_id
        r: dict = {'data_referencia': h, 'gerado_em': tempo.agora_utc(), 'definicoes': DEFINICOES}
        with self.banco.leitura() as con:
            def um(sql, *p):
                return dict(con.execute(sql, p).fetchone())

            if ctx.pode('bovinos.consultar'):
                r['rebanho'] = um(
                    "SELECT count(*) AS total_cadastrados, "
                    "coalesce(sum(ativo=1 AND condicao='VIVO'), 0) AS ativos, "
                    "coalesce(sum(ativo=0), 0) AS inativos, "
                    "coalesce(sum(ativo=1 AND condicao='VENDIDO'), 0) AS vendidos, "
                    "coalesce(sum(ativo=1 AND condicao='MORTO'), 0) AS mortos, "
                    "coalesce(sum(ativo=1 AND condicao='VIVO' AND sexo='Macho'), 0) AS machos, "
                    "coalesce(sum(ativo=1 AND condicao='VIVO' AND sexo='Fêmea'), 0) AS femeas, "
                    "coalesce(sum(situacao_alocacao='ALOCADO'), 0) AS alocados, "
                    "coalesce(sum(situacao_alocacao='PENDENTE'), 0) AS pendentes_alocacao, "
                    "round(avg(CASE WHEN ativo=1 AND condicao='VIVO' THEN peso_kg END), 2) AS peso_medio_kg "
                    "FROM bovinos WHERE fazenda_id=?", f)
            if ctx.pode('pastos.consultar'):
                lista = [dict(x) for x in con.execute(
                    "SELECT p.id, p.nome, p.tipo, p.capacidade, count(b.id) AS ocupacao FROM pastos p "
                    "LEFT JOIN bovinos b ON b.pasto_id = p.id WHERE p.fazenda_id=? AND p.ativo=1 "
                    "GROUP BY p.id ORDER BY p.nome", (f,))]
                for p in lista:
                    p['vagas'] = max(p['capacidade'] - p['ocupacao'], 0)
                    p['taxa_ocupacao'] = round(100 * p['ocupacao'] / p['capacidade'], 1)
                capacidade = sum(p['capacidade'] for p in lista)
                ocupacao = sum(p['ocupacao'] for p in lista)
                r['pastos'] = {'total': len(lista), 'disponiveis': sum(1 for p in lista if p['vagas'] > 0),
                               'lotados': sum(1 for p in lista if p['vagas'] == 0),
                               'capacidade_total': capacidade, 'ocupacao_total': ocupacao,
                               'taxa_ocupacao': round(100 * ocupacao / capacidade, 1) if capacidade else 0,
                               'lista': lista}
            if ctx.pode('vacinacoes.consultar'):
                vac = um(
                    "SELECT coalesce(sum(v.status='PENDENTE' AND b.ativo=1 AND b.condicao='VIVO'), 0) AS pendentes, "
                    "coalesce(sum(v.status='PENDENTE' AND b.ativo=1 AND b.condicao='VIVO' AND v.data_prevista < ?), 0) "
                    "  AS atrasadas, "
                    "coalesce(sum(v.status='PENDENTE' AND b.ativo=1 AND b.condicao='VIVO' "
                    "             AND v.data_prevista BETWEEN ? AND ?), 0) AS proximos_7_dias, "
                    "coalesce(sum(v.status='APLICADA'), 0) AS aplicadas, "
                    "coalesce(sum(v.status='APLICADA' AND v.data_aplicacao >= ?), 0) AS aplicadas_ultimos_30_dias "
                    "FROM vacinacoes v JOIN bovinos b ON b.id = v.bovino_id WHERE v.fazenda_id=?", h, h, h7, m30, f)
                lista_ref = reforcos(con, f, h30)
                vac['reforcos_vencidos'] = sum(1 for x in lista_ref if x['proxima_dose_em'] < h)
                vac['reforcos_proximos_30_dias'] = sum(1 for x in lista_ref if x['proxima_dose_em'] >= h)
                vac['reforcos_a_vencer'] = lista_ref[:50]
                r['vacinacao'] = vac
            if ctx.pode('manejos.consultar'):
                man = um("SELECT count(*) AS registrados_ultimos_30_dias FROM manejos "
                         "WHERE fazenda_id=? AND status='REGISTRADO' AND data_manejo >= ?", f, m30)
                man['por_categoria_ultimos_30_dias'] = {x[0]: x[1] for x in con.execute(
                    "SELECT categoria, count(*) FROM manejos WHERE fazenda_id=? AND status='REGISTRADO' "
                    "AND data_manejo >= ? GROUP BY categoria ORDER BY categoria", (f, m30))}
                r['manejos'] = man
            if ctx.pode('movimentacoes.consultar'):
                r['movimentacoes'] = um(
                    "SELECT count(*) AS ultimos_30_dias, coalesce(sum(tipo='ALOCACAO'), 0) AS alocacoes_ultimos_30_dias, "
                    "coalesce(sum(tipo='TRANSFERENCIA'), 0) AS transferencias_ultimos_30_dias FROM movimentacoes "
                    "WHERE fazenda_id=? AND fonte='SISTEMA' AND data_movimentacao >= ?", f, m30)
            if ctx.pode('atividades.consultar') or ctx.funcionario_id:
                filtro, params = ('', ()) if ctx.pode('atividades.consultar') else \
                    (' AND (responsavel_id=? OR executado_por=?)', (ctx.funcionario_id, ctx.funcionario_id))
                atv = um(
                    "SELECT coalesce(sum(status='PENDENTE'), 0) AS pendentes, "
                    "coalesce(sum(status='PENDENTE' AND prazo < ?), 0) AS atrasadas, "
                    "coalesce(sum(status='PENDENTE' AND prazo BETWEEN ? AND date(?, '+3 days')), 0) AS vencendo_3_dias, "
                    "coalesce(sum(status='CONCLUIDA' AND concluida_em >= ?), 0) AS concluidas_ultimos_30_dias "
                    f"FROM atividades WHERE fazenda_id=?{filtro}", h, h, h, tempo.utc_daqui(horas=-24 * 30), f, *params)
                atv['escopo'] = 'todas' if ctx.pode('atividades.consultar') else 'proprias'
                r['atividades'] = atv
            if ctx.pode('equipe.gerenciar') or ctx.pode('atividades.cadastrar'):
                r['equipe'] = um("SELECT coalesce(sum(f.ativo=1), 0) AS funcionarios_ativos, "
                                 "coalesce(sum(f.ativo=1 AND f.acesso_sistema=1), 0) AS com_acesso, "
                                 "coalesce(sum(f.ativo=1 AND f.acesso_sistema=0), 0) AS sem_acesso "
                                 "FROM funcionarios f WHERE f.fazenda_id=?", f)
            r['cadastros'] = um(
                "SELECT (SELECT count(*) FROM pastos WHERE fazenda_id=? AND ativo=1) AS pastos_ativos, "
                "(SELECT count(*) FROM tipos_vacina WHERE fazenda_id=? AND ativo=1) AS vacinas_ativas, "
                "(SELECT count(*) FROM medicamentos WHERE fazenda_id=? AND ativo=1) AS medicamentos_ativos", f, f, f)
            if ctx.pode('historico.consultar'):
                r['atividades_recentes'] = RepositorioHistorico(con).listar(f, None, 8)
        return r
