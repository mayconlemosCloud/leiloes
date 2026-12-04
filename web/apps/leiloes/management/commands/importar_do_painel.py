from django.core.management.base import BaseCommand, CommandError

from apps.leiloes.importar_painel import importar


class Command(BaseCommand):
    help = 'Traz um leilão do banco do painel antigo (só lê). Ex.: importar_do_painel ../painel/leilao.db 8204'

    def add_arguments(self, parser):
        parser.add_argument('banco')
        parser.add_argument('leilao', type=int)

    def handle(self, banco, leilao, **_):
        try:
            l, n = importar(banco, leilao)
        except ValueError as e:
            raise CommandError(str(e)) from e
        self.stdout.write(self.style.SUCCESS(f'{l}: {n} lotes'))
