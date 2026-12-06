"""Trabalhos da fila do módulo preços."""

from django.tasks import task


@task(queue_name='ia')  # fila só da IA: não espera a análise grátis nem a importação
def buscar_preco(lote_id: int) -> None:
    from .servicos import busca_rodar

    busca_rodar(lote_id)
