from django.db import models


class ConfigIA(models.Model):
    """Qual IA faz a análise completa e a pesquisa de preço. Uma linha só (pk=1), mudada na tela de Configurações."""

    provedor = models.CharField(max_length=20, default='claude')  # chave de settings.IA_PROVEDORES
    modelo = models.CharField(max_length=80, blank=True, default='')  # vazio = o padrão do provedor
    chave_openai = models.CharField(max_length=300, blank=True, default='')  # nunca volta para a tela inteira
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'configuração da IA'

    def __str__(self) -> str:
        return f'{self.provedor} {self.modelo}'.strip()
