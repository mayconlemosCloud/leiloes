"""Conversa com a API pública da FIPE (veiculos.fipe.org.br). Só HTTP, sem banco.

Mesmas chamadas do painel (dados/bt_fipe.py). A parte de casar o título do lote
com o modelo da FIPE ainda está no painel e vem num passo seguinte.
"""
import json
import time
import urllib.parse
import urllib.request
from decimal import Decimal

BASE = 'https://veiculos.fipe.org.br/api/veiculos/'
CABECALHO = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://veiculos.fipe.org.br/'}
CARRO = 1


class ErroFipe(Exception):
    pass


def _post(caminho, dados, tentativas=3, abrir=urllib.request.urlopen):
    corpo = urllib.parse.urlencode(dados).encode()
    erro = None
    for k in range(tentativas):
        try:
            req = urllib.request.Request(BASE + caminho, data=corpo, headers=CABECALHO)
            with abrir(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # rede instável: tenta de novo com espera
            erro = e
            time.sleep(2 * (k + 1))
    raise ErroFipe(f'{caminho}: {erro}')


def valor_em_reais(texto):
    """'R$ 72.300,00' -> Decimal('72300.00')"""
    return Decimal(texto.replace('R$', '').replace('.', '').replace(',', '.').strip())


def tabela_atual(post=_post):
    """(código, mês) da tabela mais nova. Muda todo mês."""
    tabelas = post('ConsultarTabelaDeReferencia', {})
    t = max(tabelas, key=lambda x: int(x['Codigo']))
    return int(t['Codigo']), t['Mes'].strip()


def consultar(tabela, codigo_marca, codigo_modelo, ano_modelo, combustivel, post=_post):
    """preço de um modelo/ano numa tabela. -> dict com codigo_fipe, marca, modelo, valor, mes_referencia."""
    r = post('ConsultarValorComTodosParametros', {
        'codigoTabelaReferencia': tabela, 'codigoTipoVeiculo': CARRO, 'codigoMarca': codigo_marca,
        'codigoModelo': codigo_modelo, 'anoModelo': ano_modelo, 'codigoTipoCombustivel': combustivel,
        'tipoVeiculo': 'carro', 'tipoConsulta': 'tradicional'})
    if not isinstance(r, dict) or not r.get('Valor'):
        raise ErroFipe(f'sem preço: {r}')
    return {
        'codigo_fipe': r['CodigoFipe'],
        'marca': r['Marca'],
        'modelo': r['Modelo'],
        'ano_modelo': int(r['AnoModelo']),
        'combustivel': r['Combustivel'],
        'valor': valor_em_reais(r['Valor']),
        'mes_referencia': r['MesReferencia'].strip(),
    }
