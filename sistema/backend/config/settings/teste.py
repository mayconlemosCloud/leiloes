"""Testes: banco descartável, fila que roda na hora, tempo real na memória e analista de teste sem pausa."""

from .base import *  # noqa: F403

TASKS = {
    'default': {'BACKEND': 'django.tasks.backends.immediate.ImmediateBackend', 'QUEUES': ['default', 'ia']}
}
TEMPO_REAL = 'nucleo.tempo_real.Memoria'
IA_ANALISTA = 'integracoes.tests.analista_de_teste.AnalistaDeTeste'
IA_TESTE_PAUSA = 0.0
LEITOR_CHAVE = 'chave-de-teste'
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
