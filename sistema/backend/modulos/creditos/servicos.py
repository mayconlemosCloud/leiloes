"""Movimentos do saldo. Toda escrita trava a pessoa antes de olhar o saldo: dois pedidos ao mesmo
tempo não gastam o mesmo crédito."""

from typing import Any

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import Coalesce

from nucleo.erros import ErroDeNegocio

from .models import Lancamento

Tipo = Lancamento.Tipo


def saldo(pessoa_id: int) -> int:
    return Lancamento.objects.filter(pessoa_id=pessoa_id).aggregate(s=Coalesce(Sum('quantidade'), 0))['s']


def _travar(pessoa_id: int) -> None:
    get_user_model().objects.select_for_update().filter(pk=pessoa_id).first()


def _existe(referencia: str) -> bool:
    return Lancamento.objects.filter(referencia=referencia).exists()


@transaction.atomic
def credito_comprar(*, pessoa: Any, quantidade: int, referencia: str) -> int:
    if quantidade <= 0:
        raise ErroDeNegocio('quantidade_invalida', 'A compra precisa ter pelo menos 1 relatório.')
    Lancamento.objects.get_or_create(
        referencia=f'compra:{referencia}',
        defaults={'pessoa': pessoa, 'tipo': Tipo.COMPRA, 'quantidade': quantidade},
    )
    return saldo(pessoa.pk)


@transaction.atomic
def credito_reservar(*, pessoa: Any, motivo: str) -> None:
    _travar(pessoa.pk)
    if _existe(f'reserva:{motivo}'):
        return
    if saldo(pessoa.pk) < 1:
        raise ErroDeNegocio('sem_saldo', 'Você não tem relatório disponível. Compre um pacote.', 402)
    Lancamento.objects.create(pessoa=pessoa, tipo=Tipo.RESERVA, quantidade=-1, referencia=f'reserva:{motivo}')


@transaction.atomic
def credito_usar(*, pessoa: Any, motivo: str) -> None:
    _travar(pessoa.pk)
    if not _existe(f'reserva:{motivo}') or _existe(f'devolucao:{motivo}'):
        raise ErroDeNegocio('sem_reserva', 'Não há crédito reservado para este pedido.', 409)
    Lancamento.objects.get_or_create(
        referencia=f'uso:{motivo}', defaults={'pessoa': pessoa, 'tipo': Tipo.USO, 'quantidade': 0}
    )


@transaction.atomic
def credito_devolver(*, pessoa: Any, motivo: str) -> None:
    _travar(pessoa.pk)
    if not _existe(f'reserva:{motivo}') or _existe(f'uso:{motivo}'):
        raise ErroDeNegocio('nao_devolve', 'Este crédito não pode voltar.', 409)
    Lancamento.objects.get_or_create(
        referencia=f'devolucao:{motivo}', defaults={'pessoa': pessoa, 'tipo': Tipo.DEVOLUCAO, 'quantidade': 1}
    )
