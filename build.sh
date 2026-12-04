#!/usr/bin/env bash
# Build do Render: instala o uv, sincroniza o lock e coleta os estáticos.
# Roda com as variáveis do serviço (DJANGO_SETTINGS_MODULE=...prod).
set -o errexit
set -o pipefail

curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

uv sync --frozen --no-dev
uv run python manage.py collectstatic --noinput --clear
