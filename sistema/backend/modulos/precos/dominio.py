"""Margem de revenda. Pura. A conta de "você pagaria" vem do núcleo (um lugar só)."""

import re
import statistics
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from nucleo.dinheiro import maior_lance_para, reais, total_pago

Situacao = Literal['sobra_rapido', 'so_sem_pressa', 'nao_sobra']


@dataclass(frozen=True)
class Cortes:
    rapido: Decimal  # maior lance que ainda sobra vendendo rápido
    sem_pressa: Decimal  # maior lance que ainda sobra vendendo com tempo


def cortes(venda_rapida: Decimal, sem_pressa: Decimal, comissao_pct: Decimal, taxa: Decimal) -> Cortes:
    return Cortes(
        rapido=maior_lance_para(venda_rapida, comissao_pct, taxa),
        sem_pressa=maior_lance_para(sem_pressa, comissao_pct, taxa),
    )


def situacao(lance: Decimal, c: Cortes) -> Situacao:
    if lance <= c.rapido:
        return 'sobra_rapido'
    if lance <= c.sem_pressa:
        return 'so_sem_pressa'
    return 'nao_sobra'


def sobra(venda: Decimal, lance: Decimal, comissao_pct: Decimal, taxa: Decimal) -> Decimal:
    return reais(venda - total_pago(lance, comissao_pct, taxa))


# ---- preço de mercado pelos anúncios (regra do painel atual, dominio/mercado.py) ----
_LEILAO = re.compile(r'leil[ãa]o|sinistr|recuperad[oa]|\bmonta\b|remarcad|batid', re.I)


def _tokens(s: str) -> list[str]:
    return [t for t in re.split(r'[^a-z0-9.]+', (s or '').lower()) if t]


def _motor(s: str) -> str | None:
    m = re.search(r'(?<![\d.])([1-6]\.\d)(?!\d)', s or '')
    return m.group(1) if m else None


def de_leilao(titulo: str) -> bool:
    """anúncio que se declara carro de leilão/sinistro (revende mais barato)."""
    return bool(_LEILAO.search(titulo or ''))


def resumo_anuncios(
    anuncios: list[dict], carro: str, ano: int | None, so_leilao: bool = False
) -> dict | None:
    """anuncios [{titulo, preco, km, link}] -> {mediana, n, exemplo, link} ou None. Fica só o mesmo modelo e ano
    (de preferência o mesmo motor), tira valores absurdos e usa a MEDIANA (um anúncio exagerado não puxa)."""
    modelo = [
        t
        for t in _tokens(carro)
        if not re.fullmatch(r'\d+(\.\d+)?v?|flex|aut\.?|mec\.?|turbo|tsi|\d+p\.?', t)
    ][:1]
    ano_txt = str(ano or '')[-4:]
    motor = _motor(carro)
    bons = []
    for a in anuncios or []:
        p, t = float(a.get('preco') or 0), (a.get('titulo') or '').lower()
        if p < 3000 or de_leilao(a.get('titulo') or '') != so_leilao:
            continue
        if ano_txt and ano_txt not in t:
            continue
        if modelo and modelo[0] not in t:
            continue
        bons.append(dict(a, preco=p, motor=_motor(t)))
    mesmo_motor = [a for a in bons if motor and a['motor'] == motor]
    if len(mesmo_motor) >= 3:
        bons = mesmo_motor
    if not bons:
        return None
    med = statistics.median(a['preco'] for a in bons)
    bons = [a for a in bons if 0.5 * med <= a['preco'] <= 1.8 * med]  # fora: peça, erro de digitação
    if not bons:
        return None
    med = statistics.median(a['preco'] for a in bons)
    ex = min(bons, key=lambda a: abs(a['preco'] - med))
    km = f' · {ex["km"]:,.0f} km'.replace(',', '.') if ex.get('km') else ''
    exemplo = f'R$ {ex["preco"]:,.0f}'.replace(',', '.') + km + f' · {str(ex.get("titulo", ""))[:60]}'
    return {'mediana': round(med), 'n': len(bons), 'exemplo': exemplo, 'link': ex.get('link') or ''}
