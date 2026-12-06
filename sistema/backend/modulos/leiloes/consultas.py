"""Leituras. Nada aqui grava."""

from typing import Any

from django.db.models import Count, F

from nucleo.dinheiro import conta_paga

from . import dominio
from .models import Favorito, Leilao

MAX_LEILOES = 50


def leiloes_proximos() -> list[dict[str, Any]]:
    """Os leilões para escolher, do mais perto para o mais longe (sem data vão por último)."""
    leiloes = (
        Leilao.objects.select_related('leiloeiro')
        .annotate(total_lotes=Count('lotes'))
        .order_by(F('inicio').asc(nulls_last=True), 'id')[:MAX_LEILOES]
    )
    return [
        {
            'id': leilao.id,
            'leiloeiro': leilao.leiloeiro.nome,
            'codigo': leilao.codigo,
            'nome': leilao.nome,
            'inicio': leilao.inicio,
            'lotes': leilao.total_lotes,
        }
        for leilao in leiloes
    ]


def agenda_do_leilao(*, leilao_id: int, pessoa: Any = None) -> dict[str, Any]:
    """O leilão em ordem, como agenda de jogos. Os favoritos da pessoa vêm marcados."""
    leilao = Leilao.objects.select_related('leiloeiro').get(pk=leilao_id)
    favoritos: set[int] = set()
    if pessoa is not None and pessoa.is_authenticated:
        favoritos = set(
            Favorito.objects.filter(pessoa=pessoa, lote__leilao=leilao).values_list('lote_id', flat=True)
        )
    return {
        'leilao_id': leilao.id,
        'leiloeiro': leilao.leiloeiro.nome,
        'codigo': leilao.codigo,
        'nome': leilao.nome,
        'inicio': leilao.inicio,
        'link_live': leilao.link_live,
        'link_site': leilao.link_site,
        'link_edital': leilao.link_edital,
        'importacao': leilao.importacao,
        'importando': leilao.importando,
        'lances_em': leilao.lances_em,
        'atualiza_lances': dominio.pode_atualizar_lances(
            leilao.link_site, leilao.leiloeiro.slug, leilao.codigo
        ),
        'comissao_pct': leilao.comissao_pct,
        'taxa_padrao': leilao.taxa_padrao,
        'lotes': [
            {
                'id': lote.id,
                'numero': lote.numero,
                'titulo': lote.titulo,
                'tipo': lote.tipo,
                'ano': lote.ano,
                'fipe': lote.fipe,
                'lance_inicial': lote.lance_inicial,
                'ja_tem_lance': lote.ja_tem_lance,
                'taxa': lote.taxa,
                'descricao': lote.descricao,
                'link': lote.link,
                'lance_otimo': lote.lance_otimo,
                'lance_bom': lote.lance_bom,
                'lance_maximo': lote.lance_maximo,
                'modelo_fipe': lote.modelo_fipe,
                'codigo_fipe': lote.codigo_fipe,
                'fipe_mes': lote.fipe_mes,
                'analise_aviso': lote.analise_aviso,
                'analise_estado': lote.analise_estado,
                'fotos': [foto.url or f'/api/leiloes/fotos/{foto.id}' for foto in lote.fotos.all()],
                'foto_ids': [foto.id for foto in lote.fotos.all()],
                'pagaria_inicial': (
                    conta_paga(
                        lote.lance_inicial,
                        leilao.comissao_pct,
                        lote.taxa if lote.taxa is not None else leilao.taxa_padrao,
                    ).total
                    if lote.lance_inicial is not None
                    else None
                ),
                'favorito': lote.id in favoritos,
            }
            for lote in leilao.lotes.prefetch_related('fotos')
        ],
    }
