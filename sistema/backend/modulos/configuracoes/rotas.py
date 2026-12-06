from ninja import Router, Schema
from ninja.security import django_auth

from . import servicos

rotas = Router(tags=['configurações'])


class Provedor(Schema):
    id: str
    nome: str
    explicacao: str
    precisa_chave: bool
    situacao: str  # frase curta: pronto, falta login, falta chave...


class ConfigIASaida(Schema):
    provedor: str
    modelo: str
    chave: str  # só o final (…a1b2); a chave inteira nunca volta
    provedores: list[Provedor]


class ConfigIAEntrada(Schema):
    provedor: str
    modelo: str = ''
    chave: str | None = None  # None = manter a guardada


class Modelo(Schema):
    id: str
    nome: str
    obs: str = ''
    padrao: bool = False  # o que a IA usa se ninguém escolher


class PedidoModelos(Schema):
    provedor: str
    chave: str = ''  # para listar com uma chave nova antes de salvar


@rotas.get('/ia', response=ConfigIASaida, auth=django_auth)
def ia(request):
    """Só a equipe: qual IA faz a análise completa e a pesquisa de preço."""
    return servicos.ia_ver(request.user)


@rotas.put('/ia', response=ConfigIASaida, auth=django_auth)
def ia_salvar(request, corpo: ConfigIAEntrada):
    return servicos.ia_salvar(request.user, provedor=corpo.provedor, modelo=corpo.modelo, chave=corpo.chave)


@rotas.post('/ia/modelos', response=list[Modelo], auth=django_auth)
def ia_modelos(request, corpo: PedidoModelos):
    """Os modelos que a IA oferece agora (POST para a chave não ir no endereço)."""
    return servicos.ia_modelos(request.user, corpo.provedor, corpo.chave)


class Premissas(Schema):
    """Percentuais em % (20 = 20%)."""

    desconto_limpo: float
    desconto_mecanico: float
    desconto_sinistro: float
    desconto_grave: float
    chineses_alta: float
    chineses_media: float
    preco_caindo: float
    min_anuncios_leilao: int
    neg_otima: float
    neg_boa: float
    neg_apertada: float
    neg_limite: float
    lucro_minimo: float
    cidade: str
    min_anuncios: int


@rotas.get('/revenda', response=Premissas, auth=django_auth)
def premissas(request):
    """Só a equipe: os números que montam as faixas de revenda."""
    return servicos.premissas_ver(request.user)


@rotas.put('/revenda', response=Premissas, auth=django_auth)
def premissas_salvar(request, corpo: Premissas):
    return servicos.premissas_salvar(request.user, corpo.dict())
