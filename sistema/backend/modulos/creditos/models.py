from django.conf import settings
from django.db import models


class Lancamento(models.Model):
    """Uma linha do livro-razão. Nunca se apaga nem se edita: corrigir é lançar outra linha."""

    class Tipo(models.TextChoices):
        COMPRA = 'compra', 'Compra'  # +N
        RESERVA = 'reserva', 'Reserva'  # -1 ao pedir o relatório
        USO = 'uso', 'Uso'  # 0: o relatório ficou pronto, a reserva vira gasto
        DEVOLUCAO = 'devolucao', 'Devolução'  # +1 se o relatório falhar

    pessoa = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='lancamentos')
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    quantidade = models.SmallIntegerField()
    # Chave única: repetir o mesmo pedido (clique duplo, aviso repetido do Pix) não lança de novo.
    referencia = models.CharField(max_length=160, unique=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['pessoa'], name='lancamento_pessoa')]

    def __str__(self) -> str:
        return f'{self.pessoa_id} {self.tipo} {self.quantidade:+d}'
