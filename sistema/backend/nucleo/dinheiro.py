"""A conta de dinheiro do sistema inteiro. Mora aqui e só aqui: a tela recebe o número pronto.

    você pagaria  = lance + comissão do leiloeiro + taxa do edital
    maior lance   = o maior lance em que "você pagaria" ainda cabe num valor (ex.: preço de revenda)

Frete, documento, transferência e conserto nunca entram.
"""

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

CENTAVO = Decimal('0.01')
ZERO = Decimal(0)


def reais(valor: Decimal | int | str, para_baixo: bool = False) -> Decimal:
    arredonda = ROUND_DOWN if para_baixo else ROUND_HALF_UP
    return Decimal(str(valor)).quantize(CENTAVO, rounding=arredonda)


@dataclass(frozen=True)
class ContaPaga:
    """As parcelas do que sai do bolso. A tela mostra cada uma, e a soma sempre bate com o total."""

    lance: Decimal
    comissao: Decimal
    taxa: Decimal

    @property
    def total(self) -> Decimal:
        return self.lance + self.comissao + self.taxa


def conta_paga(lance: Decimal, comissao_pct: Decimal, taxa: Decimal) -> ContaPaga:
    return ContaPaga(lance=reais(lance), comissao=reais(lance * comissao_pct / 100), taxa=reais(taxa))


def total_pago(lance: Decimal, comissao_pct: Decimal, taxa: Decimal) -> Decimal:
    """O que sai do bolso se ganhar."""
    return conta_paga(lance, comissao_pct, taxa).total


def maior_lance_para(valor: Decimal, comissao_pct: Decimal, taxa: Decimal) -> Decimal:
    """Maior lance em que total_pago(lance) ainda fica dentro de `valor`. Arredonda para baixo: nunca passa."""
    if valor <= taxa:
        return ZERO
    return reais((valor - taxa) / (1 + comissao_pct / 100), para_baixo=True)
