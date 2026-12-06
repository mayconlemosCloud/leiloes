"""Atualizar os lances da lista: leve (só a lista do site) e no máximo 1 leitura a cada 30 s por leilão."""

from decimal import Decimal

import pytest

from modulos.leiloes.models import Leiloeiro
from modulos.leiloes.portas import LeilaoNoSite, LoteNoSite, NaoDaParaLer


class SiteDeTeste:
    leituras = 0
    falhar = False

    def reconhecer(self, link):
        return LeilaoNoSite('freitas', 'Freitas', '8220')

    def lotes(self, leilao):
        SiteDeTeste.leituras += 1
        if SiteDeTeste.falhar:
            raise NaoDaParaLer('fora do ar')
        return [
            LoteNoSite(numero=29, titulo='Renault Duster', lance_inicial=Decimal(15000), ja_tem_lance=True),
            LoteNoSite(numero=28, titulo='Honda PCX 160', lance_inicial=None),  # site sem valor: não mexe
            LoteNoSite(numero=99, titulo='Lote que não temos', lance_inicial=Decimal(1000)),
        ]


@pytest.fixture
def site(settings, leilao):
    settings.SITES_LEILOEIROS = f'{__name__}.SiteDeTeste'
    SiteDeTeste.leituras, SiteDeTeste.falhar = 0, False
    leilao.link_site = 'https://www.freitasleiloeiro.com.br/Leiloes/LeilaoDetalhes?leilaoId=8220'
    leilao.save()
    lote = leilao.lotes.get(numero=29)
    lote.lance_inicial = Decimal(10000)
    lote.save()
    return leilao


def test_le_o_site_e_marca_quem_subiu(client, site):
    r = client.post(f'/api/leiloes/{site.id}/lances').json()
    duster = site.lotes.get(numero=29)
    assert r['leu'] is True and r['novos'] == [duster.id]
    assert duster.lance_inicial == 15000 and duster.ja_tem_lance is True
    assert site.lotes.get(numero=28).lance_inicial is None
    agenda = client.get(f'/api/leiloes/{site.id}/agenda').json()
    assert agenda['atualiza_lances'] is True and agenda['lances_em']


def test_no_maximo_uma_leitura_a_cada_30_s(client, site):
    client.post(f'/api/leiloes/{site.id}/lances')
    r = client.post(f'/api/leiloes/{site.id}/lances').json()
    assert r['leu'] is False and SiteDeTeste.leituras == 1


def test_site_fora_do_ar_avisa_e_deixa_tentar_de_novo(client, site):
    SiteDeTeste.falhar = True
    r = client.post(f'/api/leiloes/{site.id}/lances')
    assert r.status_code == 502 and 'não respondeu' in r.json()['mensagem']
    SiteDeTeste.falhar = False
    assert client.post(f'/api/leiloes/{site.id}/lances').json()['leu'] is True


def test_sodre_nao_le(client, site):
    site.leiloeiro = Leiloeiro.objects.create(slug='sodre', nome='Sodré')
    site.save()
    assert client.get(f'/api/leiloes/{site.id}/agenda').json()['atualiza_lances'] is False
    r = client.post(f'/api/leiloes/{site.id}/lances')
    assert r.status_code == 409 and 'Sodré' in r.json()['mensagem']


def test_leilao_do_painel_sem_link_usa_o_codigo(client, site):
    """o Freitas 04/12 veio do painel atual só com o código 8211, sem link: mostrava o aviso da Sodré."""
    site.link_site = ''
    site.codigo = '8220'
    site.save()
    assert client.get(f'/api/leiloes/{site.id}/agenda').json()['atualiza_lances'] is True
    assert client.post(f'/api/leiloes/{site.id}/lances').json()['leu'] is True
