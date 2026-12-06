from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from ninja import Router, Schema
from ninja.decorators import decorate_view
from ninja.security import django_auth
from ninja.throttling import AnonRateThrottle

from modulos.creditos import api as creditos
from nucleo.erros import ErroDeNegocio
from nucleo.tempo_real import adaptador, canal_pessoal

rotas = Router(tags=['contas'])


class Eu(Schema):
    logado: bool
    nome: str
    saldo: int
    canal_pessoal: str
    token_tempo_real: str
    equipe: bool = False  # pode cadastrar leilão e ligar o leitor


class Entrada(Schema):
    usuario: str
    senha: str


NINGUEM = {
    'logado': False,
    'nome': '',
    'saldo': 0,
    'canal_pessoal': '',
    'token_tempo_real': '',
    'equipe': False,
}


def _eu(pessoa) -> dict:
    if not pessoa.is_authenticated:
        return NINGUEM | {'token_tempo_real': adaptador().token(None)}  # visitante vê o placar ao vivo
    return {
        'logado': True,
        'nome': pessoa.get_full_name() or pessoa.get_username(),
        'saldo': creditos.saldo(pessoa.pk),
        'canal_pessoal': canal_pessoal(pessoa.pk),
        'token_tempo_real': adaptador().token(pessoa.pk),
        'equipe': pessoa.is_staff,
    }


@rotas.get('/eu', response=Eu)
@decorate_view(ensure_csrf_cookie)  # a tela pega aqui o cookie que protege os POSTs
def eu(request):
    return _eu(request.user)


@rotas.post('/entrar', response=Eu, throttle=[AnonRateThrottle('10/m')])  # freia quem tenta adivinhar senha
@decorate_view(csrf_protect)  # sem isso, outro site poderia logar a pessoa numa conta dele
def entrar(request, entrada: Entrada):
    pessoa = authenticate(request, username=entrada.usuario, password=entrada.senha)
    if pessoa is None:
        raise ErroDeNegocio('login_invalido', 'Usuário ou senha não conferem.', 401)
    login(request, pessoa)
    return _eu(pessoa)


@rotas.post('/sair', response=Eu, auth=django_auth)
def sair(request):
    logout(request)
    return NINGUEM
