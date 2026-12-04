"""Servidor: tudo por variável de ambiente; sem chave, não sobe."""
from .base import *  # noqa: F401,F403

if not SECRET_KEY:  # noqa: F405
    raise RuntimeError('defina DJANGO_SECRET_KEY')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
