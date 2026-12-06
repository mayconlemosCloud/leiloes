"""FACHADA do módulo créditos. Quem pede relatório reserva; quando fica pronto, usa; se falhar, devolve."""

from typing import Any

from . import servicos


def saldo(pessoa_id: int) -> int:
    return servicos.saldo(pessoa_id)


def comprar(*, pessoa: Any, quantidade: int, referencia: str) -> int:
    return servicos.credito_comprar(pessoa=pessoa, quantidade=quantidade, referencia=referencia)


def reservar(*, pessoa: Any, motivo: str) -> None:
    servicos.credito_reservar(pessoa=pessoa, motivo=motivo)


def usar(*, pessoa: Any, motivo: str) -> None:
    servicos.credito_usar(pessoa=pessoa, motivo=motivo)


def devolver(*, pessoa: Any, motivo: str) -> None:
    servicos.credito_devolver(pessoa=pessoa, motivo=motivo)
