"""Seu PC: debug ligado, SQLite, chave fixa só para desenvolvimento."""
from .base import *  # noqa: F401,F403

DEBUG = True
SECRET_KEY = SECRET_KEY or 'dev-somente-no-pc-nao-use-em-producao'  # noqa: F405
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# quadros reais da Freitas usados no teste do OCR (ficam no painel, não são copiados)
QUADROS_TESTE = BASE_DIR.parent / 'painel' / 'testes' / 'quadros'  # noqa: F405
VIDEO_TESTE = BASE_DIR / '.teste' / 'quadros.mp4'  # noqa: F405  (manage.py gerar_video_teste)
