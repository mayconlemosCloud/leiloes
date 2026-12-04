from django.db import models


class PrecoFipe(models.Model):
    """um preço da tabela FIPE de um mês. Mês novo = linha nova (o antigo fica de histórico)."""
    tabela = models.PositiveIntegerField(help_text='código da tabela de referência da FIPE (um por mês)')
    codigo_marca = models.PositiveIntegerField()
    codigo_modelo = models.PositiveIntegerField()
    ano_modelo = models.PositiveSmallIntegerField()        # 32000 = zero km, como na FIPE
    codigo_combustivel = models.PositiveSmallIntegerField()
    codigo_fipe = models.CharField(max_length=10)
    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=150)
    combustivel = models.CharField(max_length=20)
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    mes_referencia = models.CharField(max_length=30)       # ex.: "dezembro de 2026"
    consultado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=['tabela', 'codigo_marca', 'codigo_modelo', 'ano_modelo', 'codigo_combustivel'], name='fipe_unico_por_mes')]
        indexes = [models.Index(fields=['codigo_fipe', 'ano_modelo'])]
        verbose_name = 'preço FIPE'
        verbose_name_plural = 'preços FIPE'

    def __str__(self):
        return f'{self.modelo} {self.ano_modelo} — R$ {self.valor} ({self.mes_referencia})'
