"""API pública de leitura: o navegador baixa o catálogo uma vez e calcula o resto sozinho."""
from decimal import Decimal

from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from . import selectors
from .models import Leilao


def _num(v):
    return float(v) if isinstance(v, Decimal) else v


def _limpo(d):
    return {k: _num(v) for k, v in d.items()}


def leiloes(request):
    return JsonResponse({'leiloes': [
        {'leiloeiro': x.leiloeiro.slug, 'codigo': x.codigo, 'nome': x.nome, 'data': x.data.isoformat() if x.data else None}
        for x in selectors.leiloes_recentes()]})


def catalogo(request, leiloeiro, codigo):
    leilao = get_object_or_404(Leilao.objects.select_related('leiloeiro'), leiloeiro__slug=leiloeiro, codigo=codigo)
    return JsonResponse({
        'leilao': {'leiloeiro': leilao.leiloeiro.slug, 'codigo': leilao.codigo, 'nome': leilao.nome},
        'lotes': [_limpo(c) for c in selectors.catalogo(leilao)],
    })
