from ninja import Router, Schema
from ninja.security import django_auth

from . import servicos

rotas = Router(tags=['créditos'])


class SaldoSaida(Schema):
    saldo: int


@rotas.get('/saldo', response=SaldoSaida, auth=django_auth)
def ver_saldo(request):
    return {'saldo': servicos.saldo(request.user.pk)}
