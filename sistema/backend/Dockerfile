# syntax=docker/dockerfile:1
# Uma imagem só para API, trabalhador da fila, migração e leitor: muda apenas o comando (ver compose.yaml).
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.21 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Dependências antes do código: esta camada fica em cache enquanto o uv.lock não muda.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

COPY . .

# Arquivos do admin já versionados e comprimidos dentro da imagem (o WhiteNoise entrega).
# Os valores abaixo só existem para a configuração de produção carregar durante o build.
RUN DJANGO_SETTINGS_MODULE=config.settings.producao \
    DJANGO_SECRET_KEY=so-para-o-build \
    DJANGO_ALLOWED_HOSTS=build \
    LEITOR_CHAVE=build \
    python manage.py collectstatic --no-input

RUN useradd --system --no-create-home app
USER app

# WEB_CONCURRENCY = processos do gunicorn (ajuste pelo número de núcleos do servidor).
# FORWARDED_ALLOW_IPS=*: só o Caddy alcança a API (rede interna do Docker), então o
# X-Forwarded-Proto que ele manda é confiável.
ENV DJANGO_SETTINGS_MODULE=config.settings.producao \
    WEB_CONCURRENCY=3 \
    FORWARDED_ALLOW_IPS="*"

EXPOSE 8000
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000", "--access-logfile", "-"]
