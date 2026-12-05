"""Validação da implantação SEM Docker: reproduz a imagem definida no Dockerfile em uma pasta temporária.

    python scripts/validar_implantacao.py      (na raiz do projeto, após "npm run build" em frontend/)

O que é verificado (o mesmo que se espera do contêiner):
  1. Montagem dos arquivos da imagem (backend/v4 sem testes + frontend/dist), como no Dockerfile/.dockerignore.
  2. Inicialização com as variáveis do Dockerfile (HOST=0.0.0.0, PORT, GB_DB_PATH no "volume", GB_FRONTEND_DIST).
  3. Comando do HEALTHCHECK (idêntico ao do Dockerfile).
  4. Frontend servido pelo backend e rotas da SPA (index.html em rotas do React; 404 JSON em /api desconhecida).
  5. Comunicação frontend -> backend na mesma origem (cadastro, login, criação de dados).
  6. Persistência: o processo é encerrado e recriado sobre o mesmo "volume"; os dados continuam lá.
  7. Backup on-line (API de backup do SQLite) e restauração em um volume novo; os dados conferem.

Tudo usa banco TEMPORÁRIO de testes e senha descartável; nada é enviado para fora da máquina.
Isto NÃO substitui o teste com Docker: não valida a imagem base, o build multi-stage nem o volume do Docker.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PORTA = int(os.environ.get('VALIDAR_PORTA', '8099'))
BASE = f'http://127.0.0.1:{PORTA}'
HEALTHCHECK = ("import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/v4/saude' "
               "% os.environ.get('PORT', '8000'), timeout=4)")
resultados: list[tuple[str, bool, str]] = []


def registrar(nome, ok, obs=''):
    resultados.append((nome, ok, obs))
    print(f"{'OK   ' if ok else 'FALHA'} {nome}{'  — ' + obs if obs else ''}", flush=True)


def http(metodo, caminho, corpo=None, token=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(BASE + caminho, data=dados, method=metodo)
    if dados is not None:
        req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.headers.get('Content-Type', ''), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('Content-Type', ''), e.read()


def montar_imagem(destino: Path) -> None:
    """Equivalente aos COPY do Dockerfile respeitando o .dockerignore."""
    shutil.copytree(RAIZ / 'backend' / 'v4', destino / 'backend' / 'v4',
                    ignore=shutil.ignore_patterns('testes', '__pycache__', '*.pyc', '*.sqlite3*', '*.log'))
    shutil.copytree(RAIZ / 'frontend' / 'dist', destino / 'frontend' / 'dist')


def iniciar(app: Path, volume: Path) -> subprocess.Popen:
    env = {k: v for k, v in os.environ.items() if not k.startswith(('GB_', 'SMTP_'))}
    env.update({'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUNBUFFERED': '1', 'HOST': '0.0.0.0', 'PORT': str(PORTA),
                'GB_DB_PATH': str(volume / 'dados_v4.sqlite3'), 'GB_FRONTEND_DIST': str(app / 'frontend' / 'dist'),
                'GB_PBKDF2_ITERACOES': '100000'})
    proc = subprocess.Popen([sys.executable, 'backend/v4/servidor.py'], cwd=app, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        time.sleep(0.25)
        try:
            if http('GET', '/api/v4/saude')[0] == 200:
                return proc
        except OSError:
            pass
    proc.kill()
    raise SystemExit('servidor não iniciou')


def parar(proc: subprocess.Popen) -> None:
    proc.terminate()
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        proc.kill()


def healthcheck() -> bool:
    env = dict(os.environ, PORT=str(PORTA))
    return subprocess.run([sys.executable, '-c', HEALTHCHECK], env=env, capture_output=True).returncode == 0


def contar(token) -> dict:
    _, _, corpo = http('GET', '/api/v4/painel/indicadores', token=token)
    d = json.loads(corpo)
    return {'bovinos': d['rebanho']['total_cadastrados'], 'pastos': d['pastos']['total']}


def main() -> int:
    if not (RAIZ / 'frontend' / 'dist' / 'index.html').is_file():
        print('Execute "npm run build" em frontend/ antes.')
        return 2
    tmp = Path(tempfile.mkdtemp(prefix='gb-implantacao-'))
    app, volume, volume2, backups = tmp / 'app', tmp / 'volume', tmp / 'volume_restaurado', tmp / 'backups'
    for p in (volume, volume2, backups):
        p.mkdir()
    montar_imagem(app)
    registrar('Montagem da imagem: testes excluídos, frontend compilado incluído',
              not (app / 'backend' / 'v4' / 'testes').exists() and (app / 'frontend' / 'dist' / 'index.html').is_file())
    senha = 'impl-' + secrets.token_urlsafe(12)
    email = f'gerente.{secrets.token_hex(4)}@implantacao.test'
    proc = iniciar(app, volume)
    try:
        registrar('HEALTHCHECK do Dockerfile retorna sucesso', healthcheck())
        st, tipo, corpo = http('GET', '/api/v4/saude')
        registrar('GET /api/v4/saude', st == 200 and json.loads(corpo).get('status') == 'ok', corpo.decode())
        st, tipo, corpo = http('GET', '/')
        registrar('Frontend servido na raiz (index.html)', st == 200 and 'text/html' in tipo and b'id="root"' in corpo)
        st, tipo, corpo = http('GET', '/bovinos/qualquer-id')
        registrar('Rota da SPA (/bovinos/{id}) devolve index.html', st == 200 and b'id="root"' in corpo)
        st, tipo, corpo = http('GET', '/funcionarios')
        registrar('Rota da SPA (/funcionarios) devolve index.html', st == 200 and b'id="root"' in corpo)
        st, tipo, _ = http('GET', '/api/v4/inexistente')
        registrar('API desconhecida responde 404 em JSON (não cai na SPA)', st == 404 and 'json' in tipo)
        st, _, _ = http('DELETE', '/api/v4/bovinos/x')
        registrar('DELETE recusado (405: sem exclusão definitiva)', st == 405)
        st, _, corpo = http('POST', '/api/v4/auth/cadastro',
                            {'nome': 'Gerente Implantação', 'fazenda': 'Fazenda Implantação', 'email': email, 'senha': senha})
        registrar('Cadastro do proprietário pela API', st == 201, f'HTTP {st}')
        st, _, corpo = http('POST', '/api/v4/auth/login', {'email': email, 'senha': senha})
        token = json.loads(corpo).get('token')
        registrar('Login', st == 200 and bool(token))
        st, _, corpo = http('POST', '/api/v4/pastos', {'nome': 'Pasto Teste', 'tipo': 'Próprio', 'capacidade': 10}, token)
        registrar('Cadastro de pasto', st == 201, f'HTTP {st} {corpo[:120]!r}' if st != 201 else '')
        st, _, corpo = http('POST', '/api/v4/bovinos', {'identificacao': 'IMP-001', 'marca': 'M', 'sexo': 'Fêmea',
                                                         'raca': 'Nelore', 'data_nascimento': '2024-01-10',
                                                         'peso_kg': 320.5}, token)
        registrar('Cadastro de bovino', st == 201, f'HTTP {st} {corpo[:120]!r}' if st != 201 else '')
        antes = contar(token)
    finally:
        parar(proc)

    proc = iniciar(app, volume)   # "recriação do contêiner" sobre o mesmo volume
    try:
        st, _, corpo = http('POST', '/api/v4/auth/login', {'email': email, 'senha': senha})
        token = json.loads(corpo).get('token')
        depois = contar(token)
        registrar('Persistência após recriar o processo sobre o mesmo volume', antes == depois == {'bovinos': 1, 'pastos': 1},
                  f'antes={antes} depois={depois}')
        # Backup on-line com o servidor em execução (modo WAL): API de backup do SQLite.
        arq = backups / 'dados_v4-backup.sqlite3'
        with sqlite3.connect(volume / 'dados_v4.sqlite3') as origem, sqlite3.connect(arq) as destino:
            origem.backup(destino)
        with sqlite3.connect(arq) as b:
            integro = b.execute('PRAGMA integrity_check').fetchone()[0]
            qtd = b.execute('SELECT count(*) FROM bovinos').fetchone()[0]
        registrar('Backup on-line íntegro (integrity_check)', integro == 'ok' and qtd == 1, f'integrity={integro} bovinos={qtd}')
    finally:
        parar(proc)

    shutil.copy2(arq, volume2 / 'dados_v4.sqlite3')   # restauração: arquivo de backup vira o banco do volume novo
    proc = iniciar(app, volume2)
    try:
        st, _, corpo = http('POST', '/api/v4/auth/login', {'email': email, 'senha': senha})
        token = json.loads(corpo).get('token')
        restaurado = contar(token) if token else None
        registrar('Restauração em volume novo: login e dados conferem', restaurado == {'bovinos': 1, 'pastos': 1},
                  f'restaurado={restaurado}')
    finally:
        parar(proc)
    shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(1 for _, r, _ in resultados if r)
    print(f'\nRESULTADO: {ok}/{len(resultados)} verificações aprovadas (simulação sem Docker)')
    return 0 if ok == len(resultados) else 1


if __name__ == '__main__':
    sys.exit(main())
