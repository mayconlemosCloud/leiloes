"""Só para os TESTES automáticos (nunca roda no PC nem no servidor): responde na hora, sem custo."""

import os
import time
from collections.abc import Iterator
from decimal import Decimal

from django.conf import settings

from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, PerguntaParaIA, Resposta, Resultado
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
            parecer=_parecer(base),
        )


def _parecer(base: Decimal) -> dict:
    """parecer no formato do pedido v2, só para os testes: 6 anúncios comuns em volta da FIPE."""
    precos = [round(float(base) * f) for f in (0.90, 0.95, 1.0, 1.0, 1.05, 1.10)]
    return {
        'veredito': 'Com cuidado',
        'nota': {'valor': 7, 'descontos': ['-3: exemplo de teste']},
        'resumo': 'Parecer de teste.',
        'origem': {
            'tipo': 'financeira',
            'monta': None,
            'alertas': [],
            'base': 'ficha',
            'certeza': 'provável',
        },
        'mercado': {
            'onde_procurou': 'teste',
            'anuncios': [
                {
                    'titulo': f'Anúncio de teste {i}',
                    'preco': p,
                    'local': 'Rio/RJ',
                    'link': f'https://exemplo.test/{i}',
                    'de_leilao': False,
                }
                for i, p in enumerate(precos, start=1)
            ],
            'pares': [],
            'tendencia_preco': 'estável',
        },
        'faixa_esperada': {'faixa': 'boa', 'por_que': 'Carro limpo, documento ok (teste).'},
        'analise': {'perfil_desconto': 'Desconto – Carro limpo', 'exposicao_chineses': 'Baixa'},
    }


class ConversaDeTeste:
    """responde na hora repetindo o que recebeu (para os testes conferirem o pedido)."""

    def responder(self, pergunta: PerguntaParaIA) -> Iterator[Andamento | Resposta]:
        yield Andamento(passo=0, total=0, agora='Relendo a análise para responder')
        vende = pergunta.sistema.get('vende_por', {}).get('boa')
        yield Resposta(
            texto=f'Sobre {pergunta.bloco}: vendendo normal, {vende}. Perguntas antes: {len(pergunta.historico)}.',
            base='conta do sistema',
            corrigir='errado' in pergunta.texto.lower(),
        )
