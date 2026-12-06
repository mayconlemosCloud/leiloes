"""Trabalhos da fila do módulo leilões. Rodam no trabalhador (`manage.py db_worker`)."""

from django.tasks import task


@task
def importar_leilao(leilao_id: int) -> None:
    from .servicos import importar  # dentro da função: evita import circular

    importar(leilao_id)


@task
def analisar(lote_id: int) -> None:
    from .servicos import analisar_lote

    analisar_lote(lote_id)
