"""Catálogo público dos leilões: leiloeiro, leilão e lote. Nada aqui é dado do cliente."""
from django.db import models


class Leiloeiro(models.Model):
    slug = models.SlugField(unique=True)                   # freitas, vip, sodre...
    nome = models.CharField(max_length=80)
    site = models.URLField(blank=True)

    def __str__(self):
        return self.nome


class Leilao(models.Model):
    leiloeiro = models.ForeignKey(Leiloeiro, on_delete=models.PROTECT, related_name='leiloes')
    codigo = models.CharField(max_length=40, help_text='id do leilão no site do leiloeiro')
    nome = models.CharField(max_length=200)
    data = models.DateTimeField(null=True, blank=True)
    link = models.URLField(blank=True, help_text='página do leilão no site do leiloeiro')
    importado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['leiloeiro', 'codigo'], name='leilao_unico_por_leiloeiro')]
        ordering = ['-data']
        verbose_name = 'leilão'
        verbose_name_plural = 'leilões'

    def __str__(self):
        return f'{self.leiloeiro} — {self.nome}'


class Lote(models.Model):
    leilao = models.ForeignKey(Leilao, on_delete=models.CASCADE, related_name='lotes')
    numero = models.PositiveIntegerField()
    titulo = models.CharField(max_length=200, help_text='como o leiloeiro escreve (ex.: FIAT/TORO FREEDOM AT)')
    ano_fabricacao = models.PositiveSmallIntegerField(null=True, blank=True)
    ano_modelo = models.PositiveSmallIntegerField(null=True, blank=True)
    lance_inicial = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    taxa = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='taxa do leiloeiro, entra no total pago')
    descricao = models.TextField(blank=True, help_text='texto da ficha no site')
    avisos = models.JSONField(default=list, blank=True,
                              help_text='só para a pessoa ver (sinistro, sem documento, no estado...). NÃO mexe no limite')
    fipe = models.ForeignKey('fipe.PrecoFipe', on_delete=models.SET_NULL, null=True, blank=True, related_name='lotes')
    fipe_informada = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                         help_text='FIPE vinda de fora (painel antigo ou digitada). Vale só se não houver a consulta acima')
    fipe_informada_modelo = models.CharField(max_length=150, blank=True)
    fipe_incerta = models.BooleanField(default=False, help_text='versão incerta: usou a FIPE mais barata entre as possíveis')
    link = models.URLField(blank=True)
    situacao = models.CharField(max_length=40, blank=True, help_text='como o site mostra: ABERTO PARA LANCES, VENDIDO, CONDICIONAL...')
    lance_final = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                      help_text='maior lance no site (histórico para a previsão do preço de batida)')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['leilao', 'numero'], name='lote_unico_por_leilao')]
        ordering = ['leilao', 'numero']

    def __str__(self):
        return f'Lote {self.numero} — {self.titulo}'
