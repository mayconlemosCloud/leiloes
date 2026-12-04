"""Seu PC: debug ligado, SQLite, chave fixa só para desenvolvimento."""
from .base import *  # noqa: F401,F403

DEBUG = True
SECRET_KEY = SECRET_KEY or 'dev-somente-no-pc-nao-use-em-producao'  # noqa: F405
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
