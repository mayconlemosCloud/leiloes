"""FACHADA do módulo preços."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from modulos.leiloes import api as leiloes

from . import dominio, servicos
from .models import PrecoRevenda


@dataclass(frozen=True)
class Margem:
    venda_rapida: Decimal
    sem_pressa: Decimal
    corte_rapido: Decimal
    corte_sem_pressa: Decimal
    anuncios: int
    coletado_em: datetime


def margem_do_lote(lote_id: int) -> Margem | None:
    preco = PrecoRevenda.objects.filter(lote_id=lote_id).first()
    lote = leiloes.lote_resumo(lote_id)
    if preco is None or lote is None:
        return None
    c = dominio.cortes(preco.venda_rapida, preco.sem_pressa, lote.comissao_pct, lote.taxa)
    return Margem(
        venda_rapida=preco.venda_rapida,
        sem_pressa=preco.sem_pressa,
        corte_rapido=c.rapido,
        corte_sem_pressa=c.sem_pressa,
        anuncios=preco.anuncios,
        coletado_em=preco.atualizado_em,
    )


def registrar(*, lote_id: int, venda_rapida: Decimal, sem_pressa: Decimal, anuncios: int, fonte: str) -> None:
    servicos.preco_registrar(
        lote_id=lote_id, venda_rapida=venda_rapida, sem_pressa=sem_pressa, anuncios=anuncios, fonte=fonte
    )


def mercado_do_lote(lote_id: int) -> dict:
    return servicos.mercado_do_lote(lote_id)


def mercado_guardar(**dados) -> None:
    servicos.mercado_guardar(**dados)
