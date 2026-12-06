from datetime import datetime
from decimal import Decimal

from ninja import Router, Schema
from ninja.security import django_auth

from . import servicos

rotas = Router(tags=['preços'])


class MercadoItem(Schema):
    mediana: Decimal
    anuncios: int
    exemplo: str
    link: str
    busca: str
    fonte: str
    quando: datetime


class BuscaSituacao(Schema):
    estado: str  # pesquisando | pronto | erro
    msg: str


class MercadoSaida(Schema):
    comum: MercadoItem | None
    leilao: MercadoItem | None
    busca: BuscaSituacao | None


@rotas.get('/{lote_id}/mercado', response=MercadoSaida, auth=django_auth)
def mercado(request, lote_id: int):
    """Preço de mercado do lote: mediana dos anúncios comuns e dos de leilão (com link para conferir)."""
    return servicos.mercado_do_lote(lote_id)


@rotas.post('/{lote_id}/buscar', response=BuscaSituacao, auth=django_auth)
def buscar(request, lote_id: int):
    """Só a equipe: a IA pesquisa anúncios à venda deste carro (como o "Pedir preço à IA" do painel)."""
    return servicos.busca_pedir(pessoa=request.user, lote_id=lote_id)
