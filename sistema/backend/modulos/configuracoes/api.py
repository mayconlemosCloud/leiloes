"""Fachada: os outros módulos pedem aqui a IA escolhida na tela de Configurações."""

from . import servicos


def analista():
    return servicos.analista()


def nome_da_ia(analista_montado) -> str:
    return servicos.nome_da_ia(analista_montado)


def pesquisa_precos():
    return servicos.pesquisa_precos()
