import json
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render

from .models import Molde

GABARITO = Path(__file__).parent / 'tests'


def molde(request, slug):
    """molde ativo do leiloeiro, para o navegador recortar a tela."""
    m = get_object_or_404(Molde.objects.select_related('leiloeiro'), leiloeiro__slug=slug, ativo=True)
    return JsonResponse(m.como_json())


# ---------- página de teste do OCR no navegador (só no PC, com DEBUG) ----------

# t do vídeo -> o que está na tela (mesmos casos do painel: gravação do leilão 8204 da Freitas)
CASOS = [
    {'quadro': 't10', 'lote': 1, 'valor': 131000, 'fase': 'ABERTO'},
    {'quadro': 't800', 'lote': 1, 'valor': 131000, 'fase': 'EM PREGÃO'},
    {'quadro': 't1214', 'lote': 6, 'valor': 43000, 'fase': 'DOU-LHE DUAS'},
    {'quadro': 't2860', 'lote': 40, 'valor': 39000, 'fase': 'EM PREGÃO'},
    {'quadro': 't2872', 'lote': 40, 'valor': 39000, 'fase': 'DOU-LHE DUAS'},
    {'quadro': 't2890', 'lote': 40, 'valor': 38000, 'fase': 'EM PREGÃO'},
    {'quadro': 't3600', 'lote': 51, 'valor': 24000, 'fase': 'CONDICIONAL'},
    {'quadro': 't4400', 'lote': 60, 'valor': 129000, 'fase': 'DOU-LHE DUAS'},
    {'quadro': 't5200', 'lote': 71, 'valor': 17500, 'fase': 'DOU-LHE UMA'},
]


def _so_no_pc():
    if not settings.DEBUG:
        raise Http404


def teste_ocr(request):
    _so_no_pc()
    titulos = json.loads((GABARITO / 'titulos_8204.json').read_text(encoding='utf-8'))
    return render(request, 'moldes/teste_ocr.html', {'casos': CASOS, 'titulos': titulos})


def quadro_teste(request, nome):
    _so_no_pc()
    if nome not in {c['quadro'] for c in CASOS}:
        raise Http404
    arq = Path(settings.QUADROS_TESTE) / f'{nome}.png'
    if not arq.exists():
        raise Http404
    return FileResponse(open(arq, 'rb'), content_type='image/png')
