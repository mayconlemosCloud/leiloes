"""SÓ para os testes automáticos de tela (Playwright), num banco descartável (e2e.sqlite3): um leilão inventado
e uma pessoa com 3 créditos. Recusa rodar no banco do PC para nada inventado aparecer na tela de verdade."""

import os
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from modulos.creditos import api as creditos
from modulos.leiloes.models import Leilao, Leiloeiro, Lote

LOTES = [
    (28, 'Honda PCX 160', 'moto', 2026, None, Decimal(7000)),
    (29, 'Renault Duster', 'carro', 2014, Decimal('47526'), Decimal(18000)),
    (30, 'VW Gol Track', 'carro', 2016, Decimal('44468'), Decimal(18000)),
    (31, 'Fiat Uno Vivace', 'carro', 2015, Decimal('27154'), Decimal(12000)),
    (32, 'Shineray SHI 175S', 'moto', 2026, Decimal('14696'), Decimal(7000)),
    (117, 'Honda HR-V EX CVT', 'carro', 2016, Decimal('80770'), Decimal(33000)),
    (121, 'Caoa Chery Tiggo 5X', 'carro', 2021, None, None),
]


class Command(BaseCommand):
    help = 'Dados inventados para os testes de tela (só no banco e2e descartável).'

    @transaction.atomic
    def handle(self, *args, **opcoes):
        from django.conf import settings

        if 'e2e' not in str(settings.DATABASES['default'].get('NAME', '')):
            raise SystemExit(
                'dados_de_teste só roda no banco dos testes (e2e.sqlite3), nunca no banco de verdade.'
            )
        freitas, _ = Leiloeiro.objects.get_or_create(slug='freitas', defaults={'nome': 'Freitas'})
        leilao, _ = Leilao.objects.get_or_create(
            leiloeiro=freitas,
            codigo='exemplo',
            defaults={
                'nome': 'Leilão de teste',
                'comissao_pct': Decimal(5),
                'taxa_padrao': Decimal(850),
                'link_live': 'https://www.youtube.com/watch?v=aaaaaaaaaaa',
            },
        )
        for numero, titulo, tipo, ano, fipe, inicial in LOTES:
            Lote.objects.update_or_create(
                leilao=leilao,
                numero=numero,
                defaults={'titulo': titulo, 'tipo': tipo, 'ano': ano, 'fipe': fipe, 'lance_inicial': inicial},
            )
        Pessoa = get_user_model()
        demo, criada = Pessoa.objects.get_or_create(
            username='demo', defaults={'first_name': 'Pessoa de teste', 'is_staff': True}
        )
        if criada:
            demo.set_password(os.environ.get('DEMO_SENHA', 'demo-local-123'))
            demo.save()
        creditos.comprar(pessoa=demo, quantidade=3, referencia='semente-demo')
        self.stdout.write(
            f'Leilão de exemplo: id {leilao.id} · {leilao.lotes.count()} lotes · pessoa "demo" pronta'
        )
