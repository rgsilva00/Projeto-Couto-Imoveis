"""Configuração de desenvolvimento — usada por ``manage.py`` nesta fase."""

import os

from .base import *  # noqa: F401,F403

DEBUG = os.environ.get("DEBUG", "True").lower() in {"1", "true", "yes", "on"}
ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "[::1]",
    "testserver",
]
