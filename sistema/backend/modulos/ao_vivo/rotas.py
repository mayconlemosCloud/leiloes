import secrets

from django.conf import settings
from ninja import Router, Schema
from ninja.security import APIKeyHeader, django_auth

from nucleo.erros import ErroDeNegocio

from . import consultas, leitores, servicos
from .esquemas import LeituraEntrada, PlacarSaida

rotas = Router(tags=['ao vivo'])


class ChaveDoLeitor(APIKeyHeader):
    """Só o processo leitor grava leitura. Ele manda a chave no cabeçalho X-Leitor-Chave."""

    param_name = 'X-Leitor-Chave'

    def authenticate(self, request, key):
        if key and secrets.compare_digest(key, settings.LEITOR_CHAVE):
            return 'leitor'
        return None


@rotas.post('/{leilao_id}/leituras', response=PlacarSaida, auth=ChaveDoLeitor())
def registrar_leitura(request, leilao_id: int, entrada: LeituraEntrada):
    return servicos.leitura_registrar(leilao_id=leilao_id, **entrada.model_dump())


@rotas.get('/{leilao_id}/placar', response=PlacarSaida)
def placar(request, leilao_id: int):
    """A tela chama ao abrir e ao reconectar; depois disso o tempo real empurra as mudanças."""
    return consultas.placar_atual(leilao_id=leilao_id)


class LeitorSituacao(Schema):
    leilao_id: int
    ligado: bool
    ultima_linha: str  # o que o leitor escreveu por último (ajuda a ver se travou)


class LigarLeitor(Schema):
    video: str = ''  # vazio = o link do leilão
    desde: str = '0'  # gravação: começar neste ponto (h:mm:ss)
    quando: float | None = None  # epoch (s) em que o vídeo da pessoa estava em `desde`


def _so_equipe(request) -> None:
    if not request.user.is_staff:
        raise ErroDeNegocio('sem_permissao', 'Só a equipe liga o leitor.', 403)


@rotas.get('/{leilao_id}/leitor', response=LeitorSituacao, auth=django_auth)
def leitor_situacao(request, leilao_id: int):
    _so_equipe(request)
    return leitores.situacao(leilao_id)


@rotas.post('/{leilao_id}/leitor', response=LeitorSituacao, auth=django_auth)
def leitor_ligar(request, leilao_id: int, entrada: LigarLeitor):
    _so_equipe(request)
    return leitores.ligar(leilao_id, entrada.video, entrada.desde, entrada.quando)


@rotas.delete('/{leilao_id}/leitor', response=LeitorSituacao, auth=django_auth)
def leitor_desligar(request, leilao_id: int):
    _so_equipe(request)
    return leitores.desligar(leilao_id)
