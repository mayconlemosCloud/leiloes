"""FACHADA do módulo relatórios."""

from typing import Any

from . import dominio
from .models import Acesso, Relatorio


def tem_acesso(*, pessoa: Any, lote_id: int) -> bool:
    return Acesso.objects.filter(
        pessoa=pessoa, relatorio__lote_id=lote_id, relatorio__estado=Relatorio.Estado.PRONTO
    ).exists()


def trazer_do_painel(*, lote_id: int, parecer: dict, pessoas: list[Any]) -> None:
    """Guarda como PRONTO a análise completa que já foi feita (e paga) no painel atual, sem gastar
    crédito de novo, e dá acesso a quem a fez (a equipe)."""
    conteudo = {'achados': dominio.achados_do_parecer(parecer), 'parecer': parecer, 'fonte': 'painel_atual'}
    rel = Relatorio.objects.filter(lote_id=lote_id).first()
    if rel is None:
        rel = Relatorio.objects.create(lote_id=lote_id, estado=Relatorio.Estado.PRONTO, conteudo=conteudo)
    elif (rel.conteudo or {}).get('fonte') == 'painel_atual' or rel.estado != Relatorio.Estado.PRONTO:
        Relatorio.objects.filter(pk=rel.pk).update(
            estado=Relatorio.Estado.PRONTO, conteudo=conteudo, agora=''
        )
    for pessoa in pessoas:
        Acesso.objects.get_or_create(
            relatorio=rel,
            pessoa=pessoa,
            defaults={
                'credito': Acesso.Credito.USADO,
                'motivo_credito': 'Feita no painel atual (sem crédito novo)',
            },
        )
