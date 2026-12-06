"""Fachada: os outros módulos pedem aqui a IA escolhida na tela de Configurações."""

from . import servicos


def analista():
    return servicos.analista()


def nome_da_ia(analista_montado) -> str:
    return servicos.nome_da_ia(analista_montado)


def conversa():
    """a IA que responde as perguntas sobre a análise."""
    return servicos.conversa()


def navegador():
    """o Chrome do comprador com a ponte do Tampermonkey, ou None."""
    return servicos.navegador()


def pesquisa_precos():
    return servicos.pesquisa_precos()


def premissas_revenda() -> dict:
    """os números das faixas de revenda (Configurações › Premissas de revenda)."""
    return servicos.premissas()
