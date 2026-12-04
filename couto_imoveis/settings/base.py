"""
Configuração comum aos dois ambientes (desenvolvimento e produção).

O que muda entre ambientes fica em ``dev.py`` e, na etapa de implantação,
em ``prod.py``. O que não muda — models, views, templates, regras de
negócio — vive aqui e no código da aplicação.

Referência: documento de requisitos §10.3 e §11.1.2.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# O .env vive na raiz do projeto e nunca é versionado. Variáveis já
# exportadas no ambiente têm precedência (load_dotenv não sobrescreve).
load_dotenv(BASE_DIR / ".env")

# ---------------------------------------------------------------------------
# Segurança — valores vindos do ambiente; produção sobrescreve via Render.
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY não definida. Copie .env.example para .env e preencha."
    )

DEBUG = False
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "").split(",")
    if host.strip()
]

# Cache-busting dos estáticos: o mtime muda a cada edição, então o navegador
# não reaproveita CSS/JS antigos em desenvolvimento.
def _mtime(caminho: Path) -> int:
    try:
        return int(caminho.stat().st_mtime)
    except OSError:
        return 0


ASSET_VERSION = str(
    max(
        _mtime(BASE_DIR / "static/css/couto.css"),
        _mtime(BASE_DIR / "static/js/couto.js"),
    )
)

# ---------------------------------------------------------------------------
# Aplicações
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "core.middleware.AcessoRevogadoMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "couto_imoveis.urls"

# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
# Em vez de um diretório ``templates/`` monolítico, usamos ``views/`` com
# ``layouts/`` (esqueletos) e ``partials/`` (fragmentos carregados sob
# demanda). A herança do Django substitui os includes do PHP.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "views"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.contexto_app",
            ],
        },
    },
]

WSGI_APPLICATION = "couto_imoveis.wsgi.application"

# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------
# Em produção o Render injeta DATABASE_URL (com sslmode=require). Em
# desenvolvimento, as variáveis POSTGRES_* do .env apontam para o PostgreSQL
# local. As mesmas migrações rodam nos dois bancos.
DATABASE_URL = os.environ.get("DATABASE_URL")

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL, conn_max_age=600, conn_health_checks=True
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "couto_imoveis"),
            "USER": os.environ.get("POSTGRES_USER", "couto"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "127.0.0.1"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": 600,
            "CONN_HEALTH_CHECKS": True,
        }
    }

# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------
# Precisa ser definido antes da primeira migração — trocar depois exige
# recriar o banco (§8.4.3.3).
AUTH_USER_MODEL = "core.Usuario"

# Login por e-mail (§7.4.2). O ModelBackend continua sendo usado por
# dentro, então permissões e is_active seguem funcionando.
AUTHENTICATION_BACKENDS = ["core.auth.EmailBackend"]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "painel"
LOGOUT_REDIRECT_URL = "login"

# Sessão expira por inatividade (fluxo A3): cada requisição renova o prazo.
SESSION_COOKIE_AGE = 30 * 60
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True

# ---------------------------------------------------------------------------
# Internacionalização
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Fortaleza"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Arquivos estáticos e mídia
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Mensagens — classes do Bootstrap 5 em vez de ``error``/``success``
# ---------------------------------------------------------------------------
from django.contrib.messages import constants as messages  # noqa: E402

MESSAGE_TAGS = {
    messages.DEBUG: "secondary",
    messages.INFO: "info",
    messages.SUCCESS: "success",
    messages.WARNING: "warning",
    messages.ERROR: "danger",
}
