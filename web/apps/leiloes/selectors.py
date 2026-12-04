"""Consultas que só leem."""
from apps.limite.calculo import avaliar

from .models import Leilao, Lote


def catalogo(leilao):
    """o que o navegador baixa uma vez por leilão: lotes com FIPE, taxa e avisos.
    O limite/faixa ao vivo o navegador calcula sozinho com a mesma conta."""
    lotes = Lote.objects.filter(leilao=leilao).select_related('fipe').order_by('numero')
    return [card(lote) for lote in lotes]


def fipe_do_lote(lote):
    """(valor, modelo, mês). A consulta à FIPE manda; sem ela, vale a informada."""
    if lote.fipe:
        return lote.fipe.valor, lote.fipe.modelo, lote.fipe.mes_referencia
    if lote.fipe_informada:
        return lote.fipe_informada, lote.fipe_informada_modelo or None, None
    return None, None, None


def card(lote, lance=None, margem=None):
    fipe, modelo, mes = fipe_do_lote(lote)
    return {
        'numero': lote.numero,
        'titulo': lote.titulo,
        'ano': f'{lote.ano_fabricacao or "?"}/{lote.ano_modelo or "?"}',
        'fipe': fipe,
        'fipe_modelo': modelo,
        'fipe_mes': mes,
        'fipe_incerta': lote.fipe_incerta,
        'taxa': lote.taxa,
        'avisos': list(lote.avisos or []),
        'lance_inicial': lote.lance_inicial,
        'link': lote.link or '',
        **avaliar(fipe, lote.taxa, lance=lance, margem=margem),
    }


def leiloes_recentes(limite=30):
    return Leilao.objects.select_related('leiloeiro').order_by('-data', '-id')[:limite]
