from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from nucleo.dinheiro import conta_paga, maior_lance_para, reais, total_pago


def _reais(maximo_em_centavos: int):
    return st.integers(min_value=0, max_value=maximo_em_centavos).map(lambda c: Decimal(c) / 100)


VALORES = _reais(500_000_00)
COMISSOES = _reais(10_00)
TAXAS = _reais(5_000_00)


def test_exemplo_da_tela():
    """PCX: 12.800 de lance + 5% (640) + taxa de 850 = 14.290."""
    assert total_pago(Decimal(12800), Decimal(5), Decimal(850)) == Decimal('14290.00')


def test_valor_menor_que_a_taxa_nao_deixa_dar_lance():
    assert maior_lance_para(Decimal(500), Decimal(5), Decimal(850)) == 0


@given(valor=VALORES, comissao=COMISSOES, taxa=TAXAS)
def test_maior_lance_nunca_passa_do_valor(valor, comissao, taxa):
    """Milhares de combinações: o corte nunca faz a pessoa pagar mais que o valor,
    e 1 centavo a mais já não cabe."""
    lance = maior_lance_para(valor, comissao, taxa)
    assert lance >= 0
    if lance > 0:
        assert total_pago(lance, comissao, taxa) <= valor
        assert total_pago(lance + Decimal('0.01'), comissao, taxa) >= valor


@given(lance=VALORES, comissao=COMISSOES, taxa=TAXAS)
def test_parcelas_somam_o_total_e_batem_com_a_conta_direta(lance, comissao, taxa):
    """O que a tela mostra (lance + comissão + taxa) soma exatamente o "você pagaria",
    e dá o mesmo que arredondar a conta inteira de uma vez."""
    conta = conta_paga(lance, comissao, taxa)
    assert conta.lance + conta.comissao + conta.taxa == conta.total == total_pago(lance, comissao, taxa)
    assert conta.total == reais(lance + lance * comissao / 100 + taxa)


@given(lance=VALORES, outro=VALORES, comissao=COMISSOES, taxa=TAXAS)
def test_lance_maior_nunca_custa_menos(lance, outro, comissao, taxa):
    menor, maior = sorted([lance, outro])
    assert total_pago(menor, comissao, taxa) <= total_pago(maior, comissao, taxa)
    assert total_pago(menor, comissao, taxa) >= menor + taxa
