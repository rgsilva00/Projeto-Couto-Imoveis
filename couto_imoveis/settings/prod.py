"""Configuração de produção (Render) — §10.3 e §11.1.2.

Carregada com ``DJANGO_SETTINGS_MODULE=couto_imoveis.settings.prod``. Nada de
demonstração: credenciais, hosts e banco vêm do ambiente do serviço.
"""

from __future__ import annotations

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403

# ---------------------------------------------------------------------------
# Núcleo
# ---------------------------------------------------------------------------
DEBUG = False

if not os.environ.get("DATABASE_URL"):
    raise ImproperlyConfigured(
        "Em produção a DATABASE_URL é obrigatória (Render Postgres com sslmode=require)."
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "Defina ALLOWED_HOSTS (ex.: couto-imoveis.onrender.com)."
    )

CSRF_TRUSTED_ORIGINS = [
    origem.strip()
    for origem in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origem.strip()
]
if RENDER_EXTERNAL_HOSTNAME:
    origem = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if origem not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origem)

# ---------------------------------------------------------------------------
# Banco — a URL já foi interpretada em ``base``; aqui o SSL é obrigatório
# ---------------------------------------------------------------------------
DATABASES["default"].setdefault("OPTIONS", {})
DATABASES["default"]["OPTIONS"]["sslmode"] = os.environ.get(
    "DB_SSLMODE", "require"
)
DATABASES["default"]["CONN_MAX_AGE"] = int(
    os.environ.get("DB_CONN_MAX_AGE", "600")
)

# ---------------------------------------------------------------------------
# Estáticos — WhiteNoise serve o que o build coletou
# ---------------------------------------------------------------------------
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}
WHITENOISE_MAX_AGE = 60 * 60 * 24 * 365
WHITENOISE_KEEP_ONLY_HASHED_FILES = True

# ---------------------------------------------------------------------------
# Segurança — o Render termina o TLS e encaminha X-Forwarded-Proto
# ---------------------------------------------------------------------------
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# ---------------------------------------------------------------------------
# Logs — o Render captura o stdout
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simples": {
            "format": "{levelname} {asctime} {name} {message}",
            "style": "{",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simples",
        }
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}
