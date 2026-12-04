"""Consultas que só leem."""
from apps.limite.calculo import avaliar

from .models import Lote


def catalogo(leilao):
    """o que o navegador baixa uma vez por leilão: lotes com FIPE, taxa e avisos.
    O limite/faixa ao vivo o navegador calcula sozinho com a mesma conta."""
    lotes = Lote.objects.filter(leilao=leilao).select_related('fipe').order_by('numero')
    return [card(lote) for lote in lotes]


def card(lote, lance=None, margem=None):
    fipe = lote.fipe.valor if lote.fipe else None
    return {
        'numero': lote.numero,
        'titulo': lote.titulo,
        'ano': f'{lote.ano_fabricacao or "?"}/{lote.ano_modelo or "?"}',
        'fipe': fipe,
        'fipe_modelo': lote.fipe.modelo if lote.fipe else None,
        'fipe_mes': lote.fipe.mes_referencia if lote.fipe else None,
        'fipe_incerta': lote.fipe_incerta,
        'taxa': lote.taxa,
        'avisos': list(lote.avisos or []),
        **avaliar(fipe, lote.taxa, lance=lance, margem=margem),
    }
