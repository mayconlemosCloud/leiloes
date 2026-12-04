"""Limite de lance: só FIPE e taxas. Puro, sem banco e sem Django.

    limite     = (FIPE − taxa do leiloeiro) ÷ 1,05
    total pago = lance + 5% de comissão + taxa do leiloeiro
    faixa      = lance ÷ limite  ->  ótimo ≤ 70% · bom ≤ 85% · apertado ≤ 100% · passou > 100%

Sinistro, documento, estado do carro etc. NÃO mexem no limite: aparecem como
aviso e quem decide é a pessoa. Ela pode, se quiser, usar uma margem pessoal
(ex.: 0,80 = "só vou até 80% do limite").

Esta mesma conta roda no navegador (JavaScript); os casos de teste são os mesmos.
"""
from decimal import ROUND_HALF_UP, Decimal

COMISSAO = Decimal('0.05')
FAIXAS = (('otimo', Decimal('0.70')), ('bom', Decimal('0.85')), ('apertado', Decimal('1.00')))
PASSOU = 'passou'
_CENTAVO = Decimal('0.01')


def _dec(v):
    return None if v is None else Decimal(str(v))


def _reais(v):
    return v.quantize(_CENTAVO, rounding=ROUND_HALF_UP)


def limite(fipe, taxa=0):
    """maior lance em que o total pago (lance + 5% + taxa) ainda fica na FIPE. Sem FIPE: None."""
    fipe, taxa = _dec(fipe), _dec(taxa) or Decimal(0)
    if not fipe or fipe <= 0:
        return None
    return _reais(max(fipe - taxa, Decimal(0)) / (1 + COMISSAO))


def total_pago(lance, taxa=0):
    """o que sai do bolso se ganhar: lance + 5% + taxa. Nunca frete, transferência ou reparo."""
    lance, taxa = _dec(lance), _dec(taxa) or Decimal(0)
    if lance is None:
        return None
    return _reais(lance * (1 + COMISSAO) + taxa)


def faixa(lance, teto):
    """otimo | bom | apertado | passou (ou None sem lance/limite)."""
    lance, teto = _dec(lance), _dec(teto)
    if lance is None or not teto:
        return None
    razao = lance / teto
    for nome, ate in FAIXAS:
        if razao <= ate:
            return nome
    return PASSOU


def avaliar(fipe, taxa=0, lance=None, margem=None):
    """tudo que o card precisa. margem: fração pessoal do limite (0 < margem ≤ 1), opcional."""
    margem = _dec(margem)
    if margem is not None and not (0 < margem <= 1):
        raise ValueError('margem deve ficar entre 0 e 1')
    teto = limite(fipe, taxa)
    teto_pessoal = _reais(teto * margem) if teto is not None and margem is not None else teto
    lance_d = _dec(lance)
    return {
        'limite': teto,
        'limite_pessoal': teto_pessoal,
        'total_pago': total_pago(lance_d, taxa),
        'faixa': faixa(lance_d, teto_pessoal),
        'percentual': None if lance_d is None or not teto_pessoal else _reais(lance_d / teto_pessoal * 100),
    }
