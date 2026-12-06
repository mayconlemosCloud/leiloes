"""Servidor. Falta de segredo = não sobe (melhor que subir inseguro)."""

import os

from .base import *  # noqa: F403

SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
LEITOR_CHAVE = os.environ['LEITOR_CHAVE']
ALLOWED_HOSTS = [h for h in os.environ['DJANGO_ALLOWED_HOSTS'].split(',') if h]
DEBUG = False

# Preload do HSTS fica desligado de propósito: entrar na lista dos navegadores é difícil de desfazer.
# Liga só quando o domínio for definitivo.
SILENCED_SYSTEM_CHECKS = ['security.W021']

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
# Arquivos do admin com nome versionado e já comprimidos (o collectstatic roda na imagem Docker).
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get('DJANGO_CSRF_ORIGENS', '').split(',') if o]
