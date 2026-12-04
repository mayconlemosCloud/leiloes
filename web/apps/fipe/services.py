"""Preço FIPE com cache no banco: cada (modelo, ano, combustível, mês) é consultado uma vez só."""
from . import cliente
from .models import PrecoFipe


def preco(tabela, codigo_marca, codigo_modelo, ano_modelo, codigo_combustivel, consultar=cliente.consultar):
    """PrecoFipe do mês pedido. Já consultado: vem do banco, sem ir à FIPE."""
    chave = dict(tabela=tabela, codigo_marca=codigo_marca, codigo_modelo=codigo_modelo,
                 ano_modelo=ano_modelo, codigo_combustivel=codigo_combustivel)
    achado = PrecoFipe.objects.filter(**chave).first()
    if achado:
        return achado
    d = consultar(tabela, codigo_marca, codigo_modelo, ano_modelo, codigo_combustivel)
    obj, _ = PrecoFipe.objects.get_or_create(**chave, defaults={
        'codigo_fipe': d['codigo_fipe'], 'marca': d['marca'], 'modelo': d['modelo'], 'combustivel': d['combustivel'],
        'valor': d['valor'], 'mes_referencia': d['mes_referencia']})
    return obj
