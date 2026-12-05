# Gestão de Bovinos V4 — imagem de produção (backend V4 + frontend React compilado).
#
#   docker build -t gestao-bovinos:4 .
#   docker run -d --name gestao-bovinos -p 8000:8000 -v gestao_dados:/data --env-file .env gestao-bovinos:4
#
# O banco SQLite fica no volume /data (GB_DB_PATH). Nenhuma credencial é gravada na imagem:
# SMTP e demais segredos entram somente por variáveis de ambiente (arquivo .env fora do Git).
# HTTPS é responsabilidade da infraestrutura de hospedagem (proxy reverso / balanceador).

# ---------------------------------------------------------------- 1) build do frontend
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html frontend/vite.config.ts frontend/tsconfig.json frontend/tsconfig.app.json frontend/tsconfig.node.json ./
COPY frontend/public ./public
COPY frontend/src ./src
RUN npm run build

# ---------------------------------------------------------------- 2) imagem final (somente biblioteca padrão do Python)
FROM python:3.15-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    GB_DB_PATH=/data/dados_v4.sqlite3 \
    GB_FRONTEND_DIST=/app/frontend/dist
WORKDIR /app

# Usuário sem privilégios; o volume de dados é o único diretório gravável.
RUN groupadd --system --gid 10001 gestao \
 && useradd --system --uid 10001 --gid gestao --home-dir /app --shell /usr/sbin/nologin gestao \
 && mkdir -p /data \
 && chown gestao:gestao /data

COPY --chown=root:root backend/v4/ /app/backend/v4/
COPY --chown=root:root --from=frontend /app/frontend/dist /app/frontend/dist

USER gestao
VOLUME ["/data"]
EXPOSE 8000

# /api/v4/saude responde {"status":"ok"} sem autenticação e sem acessar dados da fazenda.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/v4/saude' % os.environ.get('PORT', '8000'), timeout=4)"]

CMD ["python", "backend/v4/servidor.py"]
