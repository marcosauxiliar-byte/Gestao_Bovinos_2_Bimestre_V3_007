"""Popula o sistema com dados fictícios para demonstração e para os casos de teste do documento 007.

Uso (com o backend rodando em outro terminal):
    python scripts/popular_dados_demo.py [URL]      (padrão: http://127.0.0.1:8000)

Cria (ou reutiliza) o gerente gerente@exemplo.com / Senha@1234 e cadastra pastos, bovinos,
movimentações, tipos de vacina, aplicações, agendamentos, medicamentos, manejos, funcionários e
atividades. Todos os dados são fictícios. Use um banco de demonstração, nunca o banco real da fazenda:
    $env:GB_DB_PATH="demo.sqlite3"; python backend/v4/servidor.py
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000').rstrip('/') + '/api/v4'
EMAIL, SENHA = 'gerente@exemplo.com', 'Senha@1234'
HOJE = date.today()


def d(dias: int) -> str:
    """Data relativa a hoje no formato AAAA-MM-DD (negativo = passado)."""
    return (HOJE + timedelta(days=dias)).isoformat()


class Api:
    def __init__(self) -> None:
        self.token: str | None = None

    def chamar(self, metodo: str, caminho: str, dados=None, silencioso: bool = False):
        corpo = json.dumps(dados).encode() if dados is not None else None
        cab = {'Content-Type': 'application/json'}
        if self.token:
            cab['Authorization'] = 'Bearer ' + self.token
        req = urllib.request.Request(BASE + caminho, data=corpo, method=metodo, headers=cab)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            erro = json.loads(e.read() or b'{}').get('error', '')
            if not silencioso:
                print(f'  aviso: {metodo} {caminho} -> {e.code} {erro}')
            return None


def main() -> int:
    api = Api()
    try:
        urllib.request.urlopen(BASE + '/saude', timeout=5)
    except Exception:
        print(f'Backend não encontrado em {BASE}. Inicie com: python backend/v4/servidor.py')
        return 1
    sessao = api.chamar('POST', '/auth/login', {'email': EMAIL, 'senha': SENHA}, silencioso=True)
    if not sessao:
        api.chamar('POST', '/auth/cadastro', {'nome': 'Carlos Pereira', 'fazenda': 'Fazenda Boa Vista',
                                              'email': EMAIL, 'senha': SENHA})
        sessao = api.chamar('POST', '/auth/login', {'email': EMAIL, 'senha': SENHA})
    if not sessao:
        print('Não foi possível entrar com o gerente de demonstração.')
        return 1
    api.token = sessao['token']
    existentes = api.chamar('GET', '/pastos') or []
    if isinstance(existentes, dict):
        existentes = next((v for v in existentes.values() if isinstance(v, list)), [])
    if existentes:
        print('A fazenda de demonstração já tem dados; nada foi alterado.')
        print(f'  Gerente: {EMAIL} / {SENHA}')
        return 0

    p1 = api.chamar('POST', '/pastos', {'nome': 'Pasto do Córrego', 'tipo': 'Próprio', 'capacidade': 50, 'area_ha': 30})
    p2 = api.chamar('POST', '/pastos', {'nome': 'Pasto da Serra', 'tipo': 'Alugado', 'capacidade': 5, 'area_ha': 12})
    api.chamar('POST', '/pastos', {'nome': 'Piquete Maternidade', 'tipo': 'Próprio', 'capacidade': 10, 'area_ha': 4})

    animais = [('Macho', 'Nelore', -630, 480), ('Fêmea', 'Nelore', -830, 420), ('Fêmea', 'Girolando', -1120, 510),
               ('Macho', 'Angus', -320, 310), ('Fêmea', 'Nelore', -150, 220), ('Macho', 'Nelore', -80, 180)]
    ids = []
    for i, (sexo, raca, nasc, peso) in enumerate(animais, 1):
        b = api.chamar('POST', '/bovinos', {'identificacao': f'{i:03d}', 'marca': 'BV', 'sexo': sexo, 'raca': raca,
                                            'data_nascimento': d(nasc), 'peso_kg': peso})
        if b:
            ids.append(b['id'])
    if p1 and p2 and len(ids) == 6:
        api.chamar('POST', '/movimentacoes', {'bovino_ids': ids[:4], 'pasto_destino_id': p1['id'],
                                              'data_movimentacao': d(-3), 'motivo': 'Alocação inicial'})
        api.chamar('POST', '/movimentacoes', {'bovino_ids': ids[4:5], 'pasto_destino_id': p2['id'],
                                              'data_movimentacao': d(-2), 'motivo': 'Alocação inicial'})

    v1 = api.chamar('POST', '/tipos-vacina', {'nome': 'Brucelose', 'sexo_indicado': 'Fêmea', 'idade_indicada': '3 a 8 meses',
                                              'idade_minima_meses': 3, 'idade_maxima_meses': 8, 'dose_unica': True})
    v2 = api.chamar('POST', '/tipos-vacina', {'nome': 'Febre aftosa', 'sexo_indicado': 'Ambos',
                                              'intervalo_reforco_dias': 180, 'intervalo_minimo_dias': 30})
    v3 = api.chamar('POST', '/tipos-vacina', {'nome': 'Raiva', 'sexo_indicado': 'Ambos',
                                              'intervalo_reforco_dias': 365, 'intervalo_minimo_dias': 30})
    if len(ids) == 6 and v1 and v2 and v3:
        api.chamar('POST', '/vacinacoes/aplicacoes', {'bovino_ids': ids[:3], 'tipo_vacina_id': v2['id'],
                                                      'data_aplicacao': d(-2), 'dose': '5 mL', 'lote_produto': 'L2026-11'})
        api.chamar('POST', '/vacinacoes/agendamentos', {'bovino_ids': ids[3:5], 'tipo_vacina_id': v3['id'],
                                                        'data_prevista': d(4)})
        api.chamar('POST', '/vacinacoes/agendamentos', {'bovino_ids': [ids[4]], 'tipo_vacina_id': v1['id'],
                                                        'data_prevista': d(10)})

    m = api.chamar('POST', '/medicamentos', {'nome': 'Ivermectina 1%', 'principio_ativo': 'Ivermectina',
                                             'apresentacao': 'Frasco 500 mL', 'unidade_dose': 'mL',
                                             'carencia_carne_dias': 35, 'carencia_leite_dias': 0})
    api.chamar('POST', '/medicamentos', {'nome': 'Oxitetraciclina', 'principio_ativo': 'Oxitetraciclina',
                                         'apresentacao': 'Frasco 50 mL', 'unidade_dose': 'mL',
                                         'carencia_carne_dias': 28, 'carencia_leite_dias': 4})
    if len(ids) == 6 and m:
        api.chamar('POST', '/manejos', {'bovino_id': ids[0], 'categoria': 'Vermífugo', 'descricao': 'Vermifugação de rotina',
                                        'data_manejo': d(-2), 'medicamento_id': m['id'], 'dose': 10,
                                        'unidade_dose': 'mL', 'via_aplicacao': 'subcutânea'})
        api.chamar('POST', '/manejos', {'bovino_id': ids[2], 'categoria': 'Lactação', 'descricao': 'Início da lactação',
                                        'data_manejo': d(-3)})

    f1 = api.chamar('POST', '/funcionarios', {'nome': 'João da Silva', 'funcao': 'Vaqueiro', 'tipo_vinculo': 'CLT',
                                              'data_inicio': d(-330), 'telefone': '(62) 99999-0000',
                                              'acesso_sistema': True, 'email': 'vaqueiro@exemplo.com',
                                              'permissoes': {'bovinos.consultar': True, 'manejos.registrar': True,
                                                             'manejos.consultar': True}})
    f2 = api.chamar('POST', '/funcionarios', {'nome': 'Pedro Souza', 'funcao': 'Tratorista', 'tipo_vinculo': 'Diarista',
                                              'data_inicio': d(-270)})
    if f1 and f2:
        api.chamar('POST', '/atividades', {'descricao': 'Consertar a cerca do piquete 2', 'responsavel_id': f2['id'], 'prazo': d(2)})
        api.chamar('POST', '/atividades', {'descricao': 'Conferir bebedouros', 'responsavel_id': f1['id'], 'prazo': d(1)})
        api.chamar('POST', '/atividades/realizadas', {'descricao': 'Reforma do cocho', 'executado_por': f2['id'],
                                                      'data_execucao': d(-2)})

    print('Dados de demonstração prontos.')
    print(f'  Gerente: {EMAIL} / {SENHA}')
    convite = (f1 or {}).get('convite') or {}
    if convite.get('codigo'):
        print(f"  Convite do funcionário vaqueiro@exemplo.com: código {convite['codigo']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
