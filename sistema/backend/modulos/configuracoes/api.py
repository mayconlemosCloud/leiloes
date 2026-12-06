"""Fachada: os outros módulos pedem aqui a IA escolhida na tela de Configurações."""

from . import servicos


def analista():
    return servicos.analista()


def pesquisa_precos():
    return servicos.pesquisa_precos()
