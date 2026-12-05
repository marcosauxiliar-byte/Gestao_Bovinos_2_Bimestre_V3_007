"""Central de notificações internas (somente dados reais do banco).

Dois tipos de notificação:

* PENDÊNCIA — situação calculada a partir do banco (vacinação atrasada, pasto
  lotado, atividade vencendo...). É recalculada periodicamente; quando a
  situação deixa de existir a notificação recebe `resolvida_em`. Pendência
  RESOLVIDA é diferente de notificação LIDA (leitura é individual).
* EVENTO — fato ocorrido (venda, morte, movimentação, nova atividade,
  permissões alteradas). Gravado na mesma transação da operação.

Duplicidade: o índice único `ux_notificacoes_aberta` garante no máximo uma
notificação em aberto por (fazenda, chave). Prazos seguem o fuso de Brasília.
Bovinos inativos, vendidos ou mortos nunca geram alertas.
"""
from __future__ import annotations

import threading
import time
from datetime import date, timedelta

from .. import tempo
from ..erros import ErroNaoEncontrado
from ..modelos import Contexto
from ..repositorios import Repositorio, _colunas_seguras
from ..seguranca import novo_id
from ..validacao import Escolha, Esquema
from .base import Servico

PRIORIDADES = ('ALTA', 'MEDIA', 'INFORMATIVA')
ESQ_LER_TODAS = Esquema({'prioridade': Escolha('Prioridade', PRIORIDADES)})


def _dm(d: str) -> str:
    return tempo.formatar_data(d)


def _plural(n: int, singular: str, plural: str) -> str:
    return f'{n} {singular if n == 1 else plural}'


# ============================================================================ repositório
class RepositorioNotificacoes(Repositorio):
    def abertas_pendencias(self, fazenda_id) -> dict:
        return {r['chave']: r for r in self._todos(
            "SELECT * FROM notificacoes WHERE fazenda_id=? AND natureza='PENDENCIA' AND resolvida_em IS NULL",
            fazenda_id)}

    def inserir(self, fazenda_id, dados: dict) -> str:
        nid = novo_id()
        self._inserir('notificacoes', {'id': nid, 'fazenda_id': fazenda_id, **dados})
        return nid

    def atualizar(self, notificacao_id, campos: dict):
        _colunas_seguras(campos)
        sets = ', '.join(f'{c}=?' for c in campos)
        self.con.execute(f'UPDATE notificacoes SET {sets}, atualizada_em=? WHERE id=?',
                         (*campos.values(), tempo.agora_utc(), notificacao_id))

    def resolver(self, notificacao_id):
        agora = tempo.agora_utc()
        self.con.execute('UPDATE notificacoes SET resolvida_em=?, atualizada_em=? WHERE id=? AND resolvida_em IS NULL',
                         (agora, agora, notificacao_id))

    @staticmethod
    def _visiveis(ctx: Contexto):
        """Cláusula de visibilidade: destinatário específico OU permissão; nunca o próprio ato."""
        perms = sorted(ctx.permissoes) or ['-']
        marcas = ','.join('?' for _ in perms)
        sql = (f'n.fazenda_id=? AND (n.destinatario_id=? OR n.permissao IN ({marcas})) '
               'AND (n.autor_id IS NULL OR n.autor_id <> ?)')
        return sql, [ctx.fazenda_id, ctx.usuario_id, *perms, ctx.usuario_id]

    def listar(self, ctx: Contexto, filtros: dict, limite=200) -> list[dict]:
        where, params = self._visiveis(ctx)
        where = [where]
        if filtros.get('prioridade'):
            where.append('n.prioridade=?'); params.append(filtros['prioridade'])
        leitura = filtros.get('leitura')
        if leitura == 'nao_lidas':
            where.append('l.lida_em IS NULL')
        elif leitura == 'lidas':
            where.append('l.lida_em IS NOT NULL')
        situacao = filtros.get('situacao') or 'abertas'
        if situacao == 'abertas':
            where.append('n.resolvida_em IS NULL')
        elif situacao == 'resolvidas':
            where.append('n.resolvida_em IS NOT NULL')
        return self._todos(
            'SELECT n.id, n.tipo, n.natureza, n.prioridade, n.titulo, n.mensagem, n.link, n.entidade, n.registro_id, '
            'n.criada_em, n.atualizada_em, n.resolvida_em, l.lida_em, (l.lida_em IS NOT NULL) AS lida '
            'FROM notificacoes n LEFT JOIN notificacoes_leituras l ON l.notificacao_id = n.id AND l.usuario_id = ? '
            'WHERE ' + ' AND '.join(where) +
            " ORDER BY (n.resolvida_em IS NOT NULL), (l.lida_em IS NOT NULL), "
            "CASE n.prioridade WHEN 'ALTA' THEN 0 WHEN 'MEDIA' THEN 1 ELSE 2 END, n.criada_em DESC, n.rowid DESC "
            'LIMIT ?', ctx.usuario_id, *params, limite)

    def contar_nao_lidas(self, ctx: Contexto) -> dict:
        where, params = self._visiveis(ctx)
        linhas = self._todos(
            'SELECT n.prioridade, count(*) AS n FROM notificacoes n '
            'LEFT JOIN notificacoes_leituras l ON l.notificacao_id = n.id AND l.usuario_id = ? '
            f'WHERE {where} AND n.resolvida_em IS NULL AND l.lida_em IS NULL GROUP BY n.prioridade',
            ctx.usuario_id, *params)
        por = {p: 0 for p in PRIORIDADES}
        for r in linhas:
            por[r['prioridade']] = r['n']
        return {'nao_lidas': sum(por.values()), 'por_prioridade': por}

    def visivel(self, ctx: Contexto, notificacao_id) -> bool:
        where, params = self._visiveis(ctx)
        return self._valor(f'SELECT 1 FROM notificacoes n WHERE n.id=? AND {where}', notificacao_id, *params) is not None

    def marcar_lida(self, notificacao_id, usuario_id) -> None:
        self.con.execute('INSERT OR IGNORE INTO notificacoes_leituras (notificacao_id, usuario_id) VALUES (?,?)',
                         (notificacao_id, usuario_id))

    def marcar_todas(self, ctx: Contexto, prioridade=None) -> int:
        where, params = self._visiveis(ctx)
        extra = ''
        if prioridade:
            extra = ' AND n.prioridade=?'; params.append(prioridade)
        cur = self.con.execute(
            'INSERT OR IGNORE INTO notificacoes_leituras (notificacao_id, usuario_id) '
            f'SELECT n.id, ? FROM notificacoes n WHERE {where} AND n.resolvida_em IS NULL{extra} '
            'AND NOT EXISTS (SELECT 1 FROM notificacoes_leituras l WHERE l.notificacao_id = n.id AND l.usuario_id = ?)',
            (ctx.usuario_id, *params, ctx.usuario_id))
        return cur.rowcount


# ============================================================================ consultas de apoio
def reforcos(con, fazenda_id, ate: str) -> list[dict]:
    """Reforços (periodicidade) vencidos ou a vencer até a data, de animais ativos e vivos."""
    return [dict(r) for r in con.execute(
        "WITH ultimas AS (SELECT bovino_id, tipo_vacina_id, max(data_aplicacao) AS ultima FROM vacinacoes "
        "                 WHERE fazenda_id=? AND status='APLICADA' GROUP BY bovino_id, tipo_vacina_id) "
        "SELECT b.id AS bovino_id, b.identificacao AS bovino_identificacao, t.id AS tipo_vacina_id, "
        "t.nome AS vacina_nome, u.ultima AS ultima_aplicacao, "
        "date(u.ultima, '+' || t.intervalo_reforco_dias || ' days') AS proxima_dose_em "
        "FROM ultimas u JOIN tipos_vacina t ON t.id = u.tipo_vacina_id "
        "JOIN bovinos b ON b.id = u.bovino_id "
        "WHERE t.ativo=1 AND t.intervalo_reforco_dias IS NOT NULL AND b.ativo=1 AND b.condicao='VIVO' "
        "AND NOT EXISTS (SELECT 1 FROM vacinacoes p WHERE p.bovino_id=u.bovino_id "
        "                AND p.tipo_vacina_id=u.tipo_vacina_id AND p.status='PENDENTE') "
        "AND date(u.ultima, '+' || t.intervalo_reforco_dias || ' days') <= ? "
        "ORDER BY proxima_dose_em, b.identificacao LIMIT 500", (fazenda_id, ate))]


def calcular_pendencias(con, fazenda_id: str, hoje: date) -> dict[str, dict]:
    """Situações atuais que exigem atenção, indexadas pela chave de deduplicação."""
    h, h3, h7 = hoje.isoformat(), (hoje + timedelta(days=3)).isoformat(), (hoje + timedelta(days=7)).isoformat()
    agora = tempo.agora_utc()
    p: dict[str, dict] = {}

    def add(chave, tipo, prioridade, titulo, mensagem, link, permissao, entidade=None, registro_id=None,
            destinatario_id=None):
        p[chave] = {'tipo': tipo, 'prioridade': prioridade, 'titulo': titulo, 'mensagem': mensagem, 'link': link,
                    'permissao': permissao, 'entidade': entidade, 'registro_id': registro_id,
                    'destinatario_id': destinatario_id}

    # 1. Vacinações agendadas: atrasadas e previstas para os próximos 7 dias
    #    (apenas bovinos ativos e vivos; agrupadas por vacina e data).
    for r in con.execute(
            "SELECT v.tipo_vacina_id, t.nome, v.data_prevista, count(*) AS n FROM vacinacoes v "
            "JOIN bovinos b ON b.id = v.bovino_id JOIN tipos_vacina t ON t.id = v.tipo_vacina_id "
            "WHERE v.fazenda_id=? AND v.status='PENDENTE' AND b.ativo=1 AND b.condicao='VIVO' AND v.data_prevista <= ? "
            "GROUP BY v.tipo_vacina_id, v.data_prevista", (fazenda_id, h7)):
        animais = _plural(r['n'], 'bovino', 'bovinos')
        if r['data_prevista'] < h:
            add(f'VAC_ATRASADA:{r["tipo_vacina_id"]}:{r["data_prevista"]}', 'VACINACAO_ATRASADA', 'ALTA',
                f'Vacinação atrasada: {r["nome"]}',
                f'{animais} com aplicação prevista para {_dm(r["data_prevista"])} ainda não vacinado(s).',
                '/vacinacoes?aba=pendentes', 'vacinacoes.consultar', 'tipos_vacina', r['tipo_vacina_id'])
        else:
            quando = 'hoje' if r['data_prevista'] == h else _dm(r['data_prevista'])
            add(f'VAC_PROXIMA:{r["tipo_vacina_id"]}:{r["data_prevista"]}', 'VACINACAO_PROXIMA', 'MEDIA',
                f'Vacinação prevista: {r["nome"]}', f'{animais} com aplicação prevista para {quando}.',
                '/vacinacoes?aba=pendentes', 'vacinacoes.consultar', 'tipos_vacina', r['tipo_vacina_id'])

    # 2. Reforços (periodicidade da vacina) vencidos ou vencendo em 7 dias.
    grupos: dict[tuple, int] = {}
    nomes: dict[str, str] = {}
    for r in reforcos(con, fazenda_id, h7):
        chave = (r['tipo_vacina_id'], r['proxima_dose_em'] < h)
        grupos[chave] = grupos.get(chave, 0) + 1
        nomes[r['tipo_vacina_id']] = r['vacina_nome']
    for (tipo_id, vencido), n in grupos.items():
        animais = _plural(n, 'bovino', 'bovinos')
        if vencido:
            add(f'REFORCO_VENCIDO:{tipo_id}', 'VACINACAO_ATRASADA', 'ALTA', f'Reforço vencido: {nomes[tipo_id]}',
                f'{animais} com reforço vencido (periodicidade da vacina).', '/vacinacoes?aba=reforcos',
                'vacinacoes.consultar', 'tipos_vacina', tipo_id)
        else:
            add(f'REFORCO_PROXIMO:{tipo_id}', 'VACINACAO_PROXIMA', 'MEDIA', f'Reforço próximo: {nomes[tipo_id]}',
                f'{animais} com reforço previsto para os próximos 7 dias.', '/vacinacoes?aba=reforcos',
                'vacinacoes.consultar', 'tipos_vacina', tipo_id)

    # 3. Bovinos pendentes de alocação (ativos e vivos sem pasto).
    n = con.execute("SELECT count(*) FROM bovinos WHERE fazenda_id=? AND situacao_alocacao='PENDENTE'",
                    (fazenda_id,)).fetchone()[0]
    if n:
        add('ALOCACAO_PENDENTE', 'ALOCACAO_PENDENTE', 'MEDIA', 'Bovinos pendentes de alocação',
            f'{_plural(n, "bovino aguarda", "bovinos aguardam")} a primeira alocação em pasto.',
            '/movimentacoes', 'bovinos.consultar')

    # 4. Pastos lotados e com ocupação entre 90% e menos de 100%.
    for r in con.execute(
            "SELECT p.id, p.nome, p.capacidade, count(b.id) AS ocupacao FROM pastos p "
            "LEFT JOIN bovinos b ON b.pasto_id = p.id WHERE p.fazenda_id=? AND p.ativo=1 GROUP BY p.id", (fazenda_id,)):
        ocup, cap = r['ocupacao'], r['capacidade']
        if ocup >= cap:
            add(f'PASTO_LOTADO:{r["id"]}', 'PASTO_LOTADO', 'ALTA', f'Pasto lotado: {r["nome"]}',
                f'Ocupação de {ocup} de {cap} animais; não há vagas.', '/pastos', 'pastos.consultar',
                'pastos', r['id'])
        elif ocup * 10 >= cap * 9:
            add(f'PASTO_QUASE:{r["id"]}', 'PASTO_QUASE_LOTADO', 'MEDIA', f'Pasto quase lotado: {r["nome"]}',
                f'Ocupação de {ocup} de {cap} animais ({round(100 * ocup / cap)}%).', '/pastos', 'pastos.consultar',
                'pastos', r['id'])

    # 5. Atividades pendentes atrasadas ou vencendo em até 3 dias.
    for r in con.execute(
            "SELECT a.id, a.descricao, a.prazo, f.nome AS responsavel, u.id AS usuario_id FROM atividades a "
            "LEFT JOIN funcionarios f ON f.id = a.responsavel_id "
            "LEFT JOIN usuarios u ON u.id = f.usuario_id AND u.ativo = 1 "
            "WHERE a.fazenda_id=? AND a.status='PENDENTE' AND a.prazo IS NOT NULL AND a.prazo <= ?", (fazenda_id, h3)):
        resp = f' Responsável: {r["responsavel"]}.' if r['responsavel'] else ''
        if r['prazo'] < h:
            add(f'ATV_ATRASADA:{r["id"]}', 'ATIVIDADE_ATRASADA', 'ALTA', 'Atividade atrasada',
                f'"{r["descricao"]}" venceu em {_dm(r["prazo"])}.{resp}', '/atividades', 'atividades.consultar',
                'atividades', r['id'], r['usuario_id'])
        else:
            quando = 'hoje' if r['prazo'] == h else f'em {_dm(r["prazo"])}'
            add(f'ATV_VENCENDO:{r["id"]}', 'ATIVIDADE_VENCENDO', 'MEDIA', 'Atividade com prazo próximo',
                f'"{r["descricao"]}" vence {quando}.{resp}', '/atividades', 'atividades.consultar',
                'atividades', r['id'], r['usuario_id'])

    # 6. Convites de acesso pendentes e expirados (não usados nem cancelados).
    for r in con.execute(
            "SELECT c.id, c.email, c.expira_em, f.nome FROM convites c LEFT JOIN funcionarios f ON f.id = c.funcionario_id "
            "WHERE c.fazenda_id=? AND c.usado_em IS NULL AND c.cancelado_em IS NULL", (fazenda_id,)):
        quem = r['nome'] or r['email']
        if r['expira_em'] <= agora:
            add(f'CONVITE_EXPIRADO:{r["id"]}', 'CONVITE_EXPIRADO', 'MEDIA', 'Convite expirado',
                f'O convite de acesso de {quem} ({r["email"]}) expirou sem ser aceito. Reenvie ou cancele.',
                '/funcionarios', 'equipe.gerenciar', 'convites', r['id'])
        else:
            add(f'CONVITE_PENDENTE:{r["id"]}', 'CONVITE_PENDENTE', 'INFORMATIVA', 'Convite pendente',
                f'{quem} ({r["email"]}) ainda não aceitou o convite de acesso.', '/funcionarios', 'equipe.gerenciar',
                'convites', r['id'])
    return p


# ============================================================================ eventos (mesma transação)
def _evento(con, ctx: Contexto, chave, tipo, prioridade, titulo, mensagem, link, permissao=None, destinatario_id=None,
            entidade=None, registro_id=None) -> None:
    if permissao is None and destinatario_id is None:
        return
    RepositorioNotificacoes(con).inserir(ctx.fazenda_id, {
        'chave': chave, 'tipo': tipo, 'natureza': 'EVENTO', 'prioridade': prioridade, 'titulo': titulo,
        'mensagem': mensagem, 'link': link, 'permissao': permissao, 'destinatario_id': destinatario_id,
        'autor_id': ctx.usuario_id, 'entidade': entidade, 'registro_id': registro_id})


def notificar_baixa(con, ctx: Contexto, bovino: dict, condicao: str, data_baixa: str, motivo: str) -> None:
    morte = condicao == 'MORTO'
    _evento(con, ctx, f'BAIXA:{bovino["id"]}:{novo_id()}', 'BOVINO_MORTE' if morte else 'BOVINO_VENDA',
            'ALTA' if morte else 'INFORMATIVA',
            f'{"Morte" if morte else "Venda"} registrada: {bovino["identificacao"]}',
            f'{"Morte" if morte else "Venda"} em {_dm(data_baixa)} registrada por {ctx.nome}. Motivo: {motivo}',
            f'/bovinos/{bovino["id"]}', permissao='bovinos.consultar', entidade='bovinos', registro_id=bovino['id'])


def notificar_movimentacao(con, ctx: Contexto, destino: dict, bovinos: list[dict], referencia: str, motivo: str) -> None:
    n = len(bovinos)
    alvo = bovinos[0]['identificacao'] if n == 1 else _plural(n, 'bovino', 'bovinos')
    _evento(con, ctx, f'MOV:{referencia}', 'MOVIMENTACAO_CONCLUIDA', 'INFORMATIVA', 'Movimentação concluída',
            f'{alvo} movimentado(s) para {destino["nome"]} por {ctx.nome}. Motivo: {motivo}', '/movimentacoes',
            permissao='movimentacoes.consultar', entidade='pastos', registro_id=destino['id'])


def notificar_atividade(con, ctx: Contexto, atividade: dict) -> None:
    usuario = atividade.get('responsavel_usuario_id')
    if not usuario or usuario == ctx.usuario_id:
        return       # responsável sem acesso ao sistema (ex.: diarista) ou o próprio autor
    prazo = f' Prazo: {_dm(atividade["prazo"])}.' if atividade.get('prazo') else ''
    _evento(con, ctx, f'ATV_NOVA:{atividade["id"]}', 'ATIVIDADE_ATRIBUIDA', 'MEDIA', 'Nova atividade atribuída',
            f'{ctx.nome} atribuiu a você: "{atividade["descricao"]}".{prazo}', '/atividades',
            destinatario_id=usuario, entidade='atividades', registro_id=atividade['id'])


def notificar_permissoes(con, ctx: Contexto, funcionario: dict, resumo: str) -> None:
    usuario = funcionario.get('usuario_id')
    if not usuario or not funcionario.get('acesso_sistema'):
        return
    _evento(con, ctx, f'PERM:{funcionario["id"]}:{novo_id()}', 'PERMISSOES_ALTERADAS', 'MEDIA',
            'Suas permissões foram alteradas', f'{ctx.nome} alterou suas permissões de acesso: {resumo}',
            '/configuracoes', destinatario_id=usuario, entidade='funcionarios', registro_id=funcionario['id'])


# ============================================================================ serviço
class ServicoNotificacoes(Servico):
    def __init__(self, banco, intervalo_segundos: int = 15):
        super().__init__(banco)
        self.intervalo = intervalo_segundos
        self._ultima: dict[str, float] = {}
        self._trava = threading.Lock()

    def sincronizar(self, fazenda_id: str, forcar: bool = False) -> dict:
        """Recalcula as pendências da fazenda: cria novas, atualiza textos e resolve as encerradas."""
        agora = time.monotonic()
        with self._trava:
            if not forcar and self.intervalo and agora - self._ultima.get(fazenda_id, -1e9) < self.intervalo:
                return {'sincronizado': False}
            self._ultima[fazenda_id] = agora
        criadas = atualizadas = resolvidas = 0
        with self.banco.transacao() as con:
            repo = RepositorioNotificacoes(con)
            atuais = calcular_pendencias(con, fazenda_id, tempo.hoje())
            abertas = repo.abertas_pendencias(fazenda_id)
            for chave, dados in atuais.items():
                existente = abertas.get(chave)
                if existente is None:
                    repo.inserir(fazenda_id, {'chave': chave, 'natureza': 'PENDENCIA', **dados})
                    criadas += 1
                    continue
                mudou = {k: dados[k] for k in ('titulo', 'mensagem', 'destinatario_id', 'prioridade')
                         if dados[k] != existente[k]}
                if mudou:
                    repo.atualizar(existente['id'], mudou)
                    atualizadas += 1
            for chave, existente in abertas.items():
                if chave not in atuais:
                    repo.resolver(existente['id'])
                    resolvidas += 1
        return {'sincronizado': True, 'criadas': criadas, 'atualizadas': atualizadas, 'resolvidas': resolvidas}

    def listar(self, ctx: Contexto, filtros: dict) -> dict:
        ctx.exigir('notificacoes.consultar')
        self.sincronizar(ctx.fazenda_id)
        with self.banco.leitura() as con:
            repo = RepositorioNotificacoes(con)
            itens = repo.listar(ctx, filtros)
            contador = repo.contar_nao_lidas(ctx)
        for i in itens:
            i['lida'] = bool(i['lida'])
            i['resolvida'] = i['resolvida_em'] is not None
        return {'itens': itens, 'total': len(itens), **contador}

    def contador(self, ctx: Contexto) -> dict:
        ctx.exigir('notificacoes.consultar')
        self.sincronizar(ctx.fazenda_id)
        with self.banco.leitura() as con:
            return RepositorioNotificacoes(con).contar_nao_lidas(ctx)

    def marcar_lida(self, ctx: Contexto, notificacao_id, dados) -> dict:
        ctx.exigir('notificacoes.consultar')
        Esquema({}).validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioNotificacoes(con)
            if not repo.visivel(ctx, notificacao_id):
                raise ErroNaoEncontrado('Notificação não encontrada')
            repo.marcar_lida(notificacao_id, ctx.usuario_id)
            return {'id': notificacao_id, 'lida': True, **repo.contar_nao_lidas(ctx)}

    def marcar_todas(self, ctx: Contexto, dados) -> dict:
        ctx.exigir('notificacoes.consultar')
        d = ESQ_LER_TODAS.validar(dados)
        with self.banco.transacao() as con:
            repo = RepositorioNotificacoes(con)
            marcadas = repo.marcar_todas(ctx, d.get('prioridade'))
            return {'marcadas': marcadas, **repo.contar_nao_lidas(ctx)}
