"""Molde v1 da Freitas: as mesmas regiões do painel (tela.REGIOES, medidas em 854x480), em fração."""
from django.db import migrations

PIXELS = {'topo': (40, 58, 770, 95), 'fase': (650, 105, 810, 138), 'caixa': (575, 145, 810, 200), 'titulo': (45, 395, 810, 418)}
LARGURA, ALTURA = 854, 480


def regioes_freitas():
    return {n: [round(x0 / LARGURA, 4), round(y0 / ALTURA, 4), round(x1 / LARGURA, 4), round(y1 / ALTURA, 4)]
            for n, (x0, y0, x1, y1) in PIXELS.items()}


def criar(apps, schema_editor):
    Leiloeiro = apps.get_model('leiloes', 'Leiloeiro')
    Molde = apps.get_model('moldes', 'Molde')
    freitas, _ = Leiloeiro.objects.get_or_create(slug='freitas', defaults={'nome': 'Freitas Leiloeiro', 'site': 'https://www.freitasleiloeiro.com.br'})
    Molde.objects.get_or_create(leiloeiro=freitas, versao=1, defaults={
        'regioes': regioes_freitas(), 'observacao': 'tela da live no YouTube (gravação do leilão 8204, 30/11/2026)'})


def desfazer(apps, schema_editor):
    apps.get_model('moldes', 'Molde').objects.filter(leiloeiro__slug='freitas', versao=1).delete()


class Migration(migrations.Migration):
    dependencies = [('moldes', '0001_initial'), ('leiloes', '0001_initial')]
    operations = [migrations.RunPython(criar, desfazer)]
