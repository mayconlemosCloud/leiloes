"""A API inteira: cada módulo entrega suas rotas e aqui elas são montadas.
O contrato (OpenAPI) sai daqui e vira os tipos do front."""

from ninja import NinjaAPI
from ninja.renderers import JSONRenderer

from modulos.ao_vivo.rotas import rotas as ao_vivo
from modulos.configuracoes.rotas import rotas as configuracoes
from modulos.contas.rotas import rotas as contas
from modulos.creditos.rotas import rotas as creditos
from modulos.leiloes.rotas import rotas as leiloes
from modulos.precos.rotas import rotas as precos
from modulos.relatorios.rotas import rotas as relatorios
from nucleo.erros import ErroDeNegocio
from nucleo.saida import Codificador


class Renderizador(JSONRenderer):
    encoder_class = Codificador  # o mesmo do tempo real


api = NinjaAPI(title='Leilões', version='1', urls_namespace='api', renderer=Renderizador())
api.add_router('/leiloes', leiloes)
api.add_router('/ao-vivo', ao_vivo)
api.add_router('/relatorios', relatorios)
api.add_router('/creditos', creditos)
api.add_router('/contas', contas)
api.add_router('/precos', precos)
api.add_router('/configuracoes', configuracoes)


@api.exception_handler(ErroDeNegocio)
def erro_de_negocio(request, exc: ErroDeNegocio):
    """Todo erro de regra sai no mesmo formato: código para a tela decidir, mensagem para a pessoa ler."""
    return api.create_response(request, {'codigo': exc.codigo, 'mensagem': exc.mensagem}, status=exc.status)
