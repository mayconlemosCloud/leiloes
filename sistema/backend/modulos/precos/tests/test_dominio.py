import json
from decimal import Decimal
from pathlib import Path

import pytest

from modulos.precos.dominio import Cortes, cortes, situacao, sobra

PCX = cortes(Decimal(16000), Decimal(18500), Decimal(5), Decimal(850))

# Os mesmos casos que a tela testa (frontend/src/lib/modulos/relatorios/situacao.test.ts).
CASOS = json.loads((Path(__file__).parents[4] / 'contrato' / 'casos' / 'situacao.json').read_text('utf-8'))


def test_cortes_do_exemplo():
    assert PCX.rapido == Decimal('14428.57')  # (16.000 − 850) ÷ 1,05, para baixo
    assert PCX.sem_pressa == Decimal('16809.52')
    assert CASOS['cortes'] == {'rapido': float(PCX.rapido), 'sem_pressa': float(PCX.sem_pressa)}


@pytest.mark.parametrize('caso', CASOS['casos'], ids=lambda c: str(c['lance']))
def test_situacao_pela_margem(caso):
    c = Cortes(Decimal(str(CASOS['cortes']['rapido'])), Decimal(str(CASOS['cortes']['sem_pressa'])))
    assert situacao(Decimal(str(caso['lance'])), c) == caso['situacao']


def test_sobra_do_exemplo():
    assert sobra(Decimal(16000), Decimal(12800), Decimal(5), Decimal(850)) == Decimal('1710.00')
    assert sobra(Decimal(18500), Decimal(12800), Decimal(5), Decimal(850)) == Decimal('4210.00')


def test_resumo_dos_anuncios_usa_a_mediana_do_mesmo_modelo_e_ano():
    from modulos.precos.dominio import resumo_anuncios

    anuncios = [
        {'titulo': 'Honda PCX 160 2026', 'preco': 18000, 'link': 'a'},
        {'titulo': 'Honda PCX 160 2026', 'preco': 19000, 'link': 'b'},
        {'titulo': 'Honda PCX 160 2026', 'preco': 20000, 'link': 'c'},
        {'titulo': 'Honda PCX 160 2026 de leilão', 'preco': 12000, 'link': 'd'},  # de leilão: fica de fora
        {'titulo': 'Honda PCX 160 2020', 'preco': 13000, 'link': 'e'},  # outro ano
        {'titulo': 'Honda PCX 160 2026 peça', 'preco': 900, 'link': 'f'},  # peça / parcela
    ]
    r = resumo_anuncios(anuncios, 'Honda PCX 160', 2026)
    assert (r['mediana'], r['n'], r['link']) == (19000, 3, 'b')
    assert resumo_anuncios(anuncios, 'Honda PCX 160', 2026, so_leilao=True)['mediana'] == 12000
