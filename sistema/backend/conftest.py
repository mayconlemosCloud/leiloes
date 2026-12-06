"""Dados de teste compartilhados. Ficam aqui (fora dos módulos) para nenhum teste precisar
mexer por dentro de outro módulo."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from modulos.creditos import api as creditos
from modulos.leiloes.models import Leilao, Leiloeiro, Lote
from nucleo.tempo_real import adaptador


@pytest.fixture
def mensagens():
    """O que foi publicado no tempo real durante o teste (adaptador Memoria)."""
    memoria = adaptador()
    memoria.mensagens.clear()
    return memoria.mensagens


@pytest.fixture
def leilao(db):
    freitas = Leiloeiro.objects.create(slug='freitas', nome='Freitas')
    leilao = Leilao.objects.create(
        leiloeiro=freitas, codigo='8220', comissao_pct=Decimal(5), taxa_padrao=Decimal(850)
    )
    Lote.objects.create(leilao=leilao, numero=29, titulo='Renault Duster', fipe=Decimal('47526'))
    Lote.objects.create(leilao=leilao, numero=28, titulo='Honda PCX 160', tipo='moto')
    return leilao


@pytest.fixture
def lote(leilao):
    return leilao.lotes.get(numero=28)


@pytest.fixture
def nova_pessoa(db):
    def criar(nome: str = 'ana', relatorios: int = 0):
        pessoa = get_user_model().objects.create_user(username=nome, password='senha-de-teste')
        if relatorios:
            creditos.comprar(pessoa=pessoa, quantidade=relatorios, referencia=f'teste-{nome}')
        return pessoa

    return criar
