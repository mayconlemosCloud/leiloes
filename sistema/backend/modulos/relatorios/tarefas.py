"""Trabalhos da fila: finos, só chamam o serviço. Rodam no trabalhador (`manage.py db_worker`)."""

from django.tasks import task


@task(queue_name='ia')  # fila só da IA: não espera a análise grátis nem a importação
def gerar_relatorio(relatorio_id: int) -> None:
    from .servicos import relatorio_gerar  # dentro da função: evita import circular

    relatorio_gerar(relatorio_id)


@task(queue_name='ia')
def responder_pergunta(pergunta_id: int) -> None:
    from .servicos import pergunta_responder

    pergunta_responder(pergunta_id)
