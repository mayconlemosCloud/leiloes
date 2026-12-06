"""Porta do tempo real. Os módulos só chamam publicar_apos_commit(); quem entrega é o adaptador
escolhido em settings.TEMPO_REAL (Memoria no PC e nos testes, Centrifugo no servidor)."""

from functools import cache
from typing import Any, Protocol

from django.conf import settings
from django.db import transaction
from django.utils.module_loading import import_string


class TempoReal(Protocol):
    def publicar(self, canal: str, dado: dict[str, Any]) -> None: ...

    def token(self, pessoa_id: int | None) -> str:
        """Token de conexão. None = visitante: conecta, mas só assina canal público."""
        ...


class Memoria:
    """Guarda as mensagens na memória. Serve para o PC sem Centrifugo e para os testes.
    Token vazio avisa a tela que não há tempo real: ela passa a consultar a API de tempos em tempos."""

    def __init__(self) -> None:
        self.mensagens: list[tuple[str, dict[str, Any]]] = []

    def publicar(self, canal: str, dado: dict[str, Any]) -> None:
        self.mensagens.append((canal, dado))

    def token(self, pessoa_id: int | None) -> str:
        return ''


@cache
def adaptador() -> TempoReal:
    return import_string(settings.TEMPO_REAL)()


def publicar_apos_commit(canal: str, dado: dict[str, Any]) -> None:
    """Avisa as telas só depois que o banco gravou: se a transação desfizer, ninguém é avisado.
    Falha ao avisar não desfaz a gravação (robust); a tela busca o estado de novo ao reconectar."""
    transaction.on_commit(lambda: adaptador().publicar(canal, dado), robust=True)


def canal_pessoal(pessoa_id: int) -> str:
    """Canal que só a própria pessoa consegue assinar (o '#' limita ao usuário no Centrifugo)."""
    return f'pessoal:#{pessoa_id}'
