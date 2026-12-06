"""Cria a pessoa da equipe (admin) do PC: usuário "demo". Senha: variável DEMO_SENHA (padrão abaixo).
Não cria leilão nem crédito: os leilões vêm do cadastro (link do site) e a equipe não usa crédito."""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Cria a pessoa da equipe "demo" (admin, sem crédito).'

    def handle(self, *args, **opcoes):
        pessoa, criada = get_user_model().objects.get_or_create(
            username='demo', defaults={'first_name': 'Equipe', 'is_staff': True}
        )
        if criada:
            pessoa.set_password(os.environ.get('DEMO_SENHA', 'demo-local-123'))
            pessoa.save()
        self.stdout.write('Pessoa "demo" da equipe pronta.' if criada else 'Pessoa "demo" já existia.')
