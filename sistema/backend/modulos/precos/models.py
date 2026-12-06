from django.db import models

from nucleo.modelos import ModeloBase


class PrecoRevenda(ModeloBase):
    """Quanto o carro vende depois de arrumado. Vem dos anúncios; é preço pedido, não vendido."""

    lote = models.OneToOneField('leiloes.Lote', on_delete=models.CASCADE, related_name='+')
    venda_rapida = models.DecimalField(max_digits=12, decimal_places=2)
    sem_pressa = models.DecimalField(max_digits=12, decimal_places=2)
    anuncios = models.PositiveSmallIntegerField(default=0)
    fonte = models.CharField(max_length=60, blank=True)

    def __str__(self) -> str:
        return f'Lote {self.lote_id}: {self.venda_rapida} / {self.sem_pressa}'


class Mercado(ModeloBase):
    """Preço de mercado do lote: MEDIANA dos anúncios do mesmo modelo e ano (como o painel atual).
    comum = anúncios normais · leilao = anúncios que dizem ser carro de leilão/sinistro."""

    class Tipo(models.TextChoices):
        COMUM = 'comum', 'Anúncios comuns'
        LEILAO = 'leilao', 'Anúncios de carro de leilão'

    lote = models.ForeignKey('leiloes.Lote', on_delete=models.CASCADE, related_name='+')
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    mediana = models.DecimalField(max_digits=12, decimal_places=2)
    anuncios = models.PositiveSmallIntegerField(default=0)
    exemplo = models.CharField(max_length=300, blank=True)
    link = models.URLField(max_length=600, blank=True)  # um anúncio perto da mediana
    busca = models.URLField(max_length=600, blank=True)  # a busca feita (para conferir)
    fonte = models.CharField(max_length=60, blank=True)  # 'OLX (painel atual)' ou 'pesquisa da IA'

    class Meta:
        constraints = [models.UniqueConstraint(fields=['lote', 'tipo'], name='mercado_unico')]


class BuscaPreco(ModeloBase):
    """Andamento da pesquisa de preço pedida pela pessoa (a IA pesquisa anúncios na internet)."""

    lote = models.OneToOneField('leiloes.Lote', on_delete=models.CASCADE, related_name='+')
    estado = models.CharField(max_length=12, default='pesquisando')  # pesquisando | pronto | erro
    msg = models.CharField(max_length=300, blank=True)
