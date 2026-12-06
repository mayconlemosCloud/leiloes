"""Só para os TESTES automáticos (nunca roda no PC nem no servidor): responde na hora, sem custo."""

import os
import time
from collections.abc import Iterator
from decimal import Decimal

from django.conf import settings

from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, Resultado
from nucleo.dinheiro import reais

FOTOS = 15


class AnalistaDeTeste:
    def __init__(self, pausa: float | None = None) -> None:
        self.pausa = (
            float(getattr(settings, 'IA_TESTE_PAUSA', os.environ.get('IA_TESTE_PAUSA', 0)))
            if pausa is None
            else pausa
        )

    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        for foto in range(1, FOTOS + 1):
            yield Andamento(passo=foto, total=FOTOS, agora=f'Olhando a foto {foto} de {FOTOS}')
            if self.pausa:
                time.sleep(self.pausa)
        base = lote.fipe or Decimal(20000)
        yield Resultado(
            achados=(Achado('aviso', 'Exemplo de achado', 'só nos testes'),),
            venda_rapida=reais(base * Decimal('0.80')),
            sem_pressa=reais(base * Decimal('0.92')),
            anuncios=0,
            fonte='teste',
        )
