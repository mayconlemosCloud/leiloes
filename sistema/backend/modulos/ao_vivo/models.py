from django.db import models
from django.utils import timezone


class Leitura(models.Model):
    """O que o leitor viu num instante. Fica guardado para conferir depois."""

    class Origem(models.TextChoices):
        VIDEO = 'video', 'Vídeo'
        SITE = 'site', 'Site do leiloeiro'
        PONTE = 'ponte', 'Ponte do navegador'
        MANUAL = 'manual', 'Digitado'

    leilao = models.ForeignKey('leiloes.Leilao', on_delete=models.CASCADE, related_name='+')
    lote_numero = models.PositiveIntegerField(null=True, blank=True)
    lance = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    fase = models.CharField(max_length=20, blank=True)
    origem = models.CharField(max_length=10, choices=Origem.choices)
    lida_em = models.DateTimeField(default=timezone.now)
    # Momento do vídeo que foi lido: horário real (live) e segundo da gravação. Servem para mostrar
    # se o placar está à frente ou atrás do vídeo que a pessoa vê.
    quadro_em = models.DateTimeField(null=True, blank=True)
    video_t = models.FloatField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=['leilao', '-lida_em'], name='leitura_recente')]

    def __str__(self) -> str:
        return f'{self.leilao_id} lote {self.lote_numero} {self.lance}'


class Placar(models.Model):
    """O estado atual de cada leilão: é o que todas as telas mostram. A versão só sobe."""

    leilao = models.OneToOneField(
        'leiloes.Leilao', on_delete=models.CASCADE, primary_key=True, related_name='+'
    )
    lote_id = models.PositiveBigIntegerField(null=True, blank=True)
    lote_numero = models.PositiveIntegerField(null=True, blank=True)
    titulo = models.CharField(max_length=200, blank=True)
    lance = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    # As parcelas do "pagaria" vão prontas para a tela explicar o número sem fazer conta.
    comissao_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    comissao = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    taxa = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    pagaria = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    fase = models.CharField(max_length=20, blank=True)
    quadro_em = models.DateTimeField(null=True, blank=True)
    video_t = models.FloatField(null=True, blank=True)
    versao = models.PositiveIntegerField(default=0)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f'Placar {self.leilao_id} v{self.versao}'
