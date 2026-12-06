from decimal import Decimal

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


def _pct(padrao: str):
    return models.DecimalField(max_digits=5, decimal_places=2, default=Decimal(padrao))


class PremissasRevenda(models.Model):
    """Os números das faixas de revenda (protótipo aprovado em 06/12). Uma linha só (pk=1), mudada na tela
    Configurações › Premissas de revenda. Percentuais em % (20 = 20%)."""

    # quanto carro de leilão vale menos que o comum, pelo estado (usado quando faltam anúncios de leilão)
    desconto_limpo = _pct('20')
    desconto_mecanico = _pct('30')
    desconto_sinistro = _pct('35')
    desconto_grave = _pct('40')
    # a mais no desconto: o modelo sofre concorrência dos chineses (alta/média) e o preço já está caindo
    chineses_alta = _pct('5')
    chineses_media = _pct('2')
    preco_caindo = _pct('3')
    min_anuncios_leilao = models.PositiveSmallIntegerField(default=5)
    # negociação de cada faixa: quanto sai abaixo do anúncio
    neg_otima = _pct('2')
    neg_boa = _pct('5')
    neg_apertada = _pct('8')
    neg_limite = _pct('15')
    # faixas de LANCE (calculadora ao vivo): cada uma garante este lucro, em % da revenda
    lucro_minimo = _pct('10')
    # onde a IA procura anúncios
    cidade = models.CharField(max_length=60, default='RJ')
    min_anuncios = models.PositiveSmallIntegerField(default=5)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'premissas de revenda'
        verbose_name_plural = 'premissas de revenda'

    def __str__(self) -> str:
        return 'Premissas de revenda'
