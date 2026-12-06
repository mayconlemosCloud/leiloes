from django.conf import settings
from django.db import models

from nucleo.modelos import ModeloBase


class Leiloeiro(ModeloBase):
    slug = models.SlugField(unique=True)
    nome = models.CharField(max_length=80)

    def __str__(self) -> str:
        return self.nome


class Leilao(ModeloBase):
    leiloeiro = models.ForeignKey(Leiloeiro, on_delete=models.PROTECT, related_name='leiloes')
    codigo = models.CharField(max_length=40)
    nome = models.CharField(max_length=120, blank=True)
    inicio = models.DateTimeField(null=True, blank=True)
    comissao_pct = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    taxa_padrao = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    link_live = models.URLField(blank=True)
    link_site = models.URLField(
        blank=True, help_text='Página do leilão no site do leiloeiro (onde dá o lance).'
    )
    link_edital = models.URLField(blank=True, help_text='PDF ou página do edital.')
    # O que a importação está fazendo ("Lendo fichas: 12 de 80") ou o último resultado.
    importacao = models.CharField(max_length=300, blank=True)
    importando = models.BooleanField(default=False)
    # última leitura leve dos lances no site (botão "Atualizar" da lista e a cada 3 min)
    lances_em = models.DateTimeField(null=True, blank=True)
    painel_id = models.IntegerField(null=True, blank=True, help_text='Id do leilão no banco do painel atual.')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['leiloeiro', 'codigo'], name='leilao_unico_no_leiloeiro')
        ]

    def __str__(self) -> str:
        return f'{self.leiloeiro} {self.codigo}'


class Lote(ModeloBase):
    class Tipo(models.TextChoices):
        CARRO = 'carro', 'Carro'
        MOTO = 'moto', 'Moto'

    leilao = models.ForeignKey(Leilao, on_delete=models.CASCADE, related_name='lotes')
    numero = models.PositiveIntegerField()
    titulo = models.CharField(max_length=200)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.CARRO)
    ano = models.PositiveSmallIntegerField(null=True, blank=True)
    fipe = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    lance_inicial = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    # o site já mostra um lance dado antes da live: então lance_inicial é o lance atual, não o inicial
    ja_tem_lance = models.BooleanField(default=False)
    taxa = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, help_text='Vazio = taxa padrão do leilão.'
    )
    descricao = models.TextField(blank=True)
    link = models.URLField(blank=True, help_text='Página do lote no site do leiloeiro.')
    # Análise sem IA que veio do painel atual: até quanto dar de lance (ótimo, bom, máximo).
    lance_otimo = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    lance_bom = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    lance_maximo = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    # De onde veio a FIPE (para conferir no site oficial) e o resultado da análise grátis.
    modelo_fipe = models.CharField(max_length=120, blank=True)
    codigo_fipe = models.CharField(max_length=12, blank=True)
    fipe_mes = models.CharField(max_length=30, blank=True)
    analise_aviso = models.CharField(max_length=300, blank=True)
    analise_estado = models.CharField(max_length=12, blank=True)  # '', na_fila, pronta, erro

    class Meta:
        ordering = ['numero']
        constraints = [models.UniqueConstraint(fields=['leilao', 'numero'], name='lote_unico_no_leilao')]

    def __str__(self) -> str:
        return f'Lote {self.numero} · {self.titulo}'


class Favorito(ModeloBase):
    pessoa = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favoritos')
    lote = models.ForeignKey(Lote, on_delete=models.CASCADE, related_name='favoritos')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['pessoa', 'lote'], name='favorito_unico')]

    def __str__(self) -> str:
        return f'{self.pessoa} ★ {self.lote}'


class Foto(ModeloBase):
    """Foto do lote enviada pela equipe (nada é copiado do site do leiloeiro)."""

    lote = models.ForeignKey(Lote, on_delete=models.CASCADE, related_name='fotos')
    arquivo = models.FileField(upload_to='lotes/%Y/%m/', blank=True)
    url = models.URLField(max_length=500, blank=True, help_text='Foto no site do leiloeiro (não baixada).')
    ordem = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['ordem', 'id']

    def __str__(self) -> str:
        return f'Foto {self.ordem} · {self.lote}'
