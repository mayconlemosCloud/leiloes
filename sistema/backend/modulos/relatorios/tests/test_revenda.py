"""Faixas de revenda (protótipo aprovado em 06/12): a IA traz anúncios, a conta é do sistema."""

import json
from collections.abc import Iterator
from decimal import Decimal

import pytest

from modulos.relatorios import dominio
from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, Resultado

PREMISSAS = {
    'desconto_limpo': 20.0,
    'desconto_mecanico': 30.0,
    'desconto_sinistro': 35.0,
    'desconto_grave': 40.0,
    'chineses_alta': 5.0,
    'chineses_media': 2.0,
    'preco_caindo': 3.0,
    'min_anuncios_leilao': 5,
    'neg_otima': 2.0,
    'neg_boa': 5.0,
    'neg_apertada': 8.0,
    'neg_limite': 15.0,
    'cidade': 'RJ',
    'min_anuncios': 5,
}
COMUNS = [30000, 32000, 34000, 36000, 38000]


def _anuncios(precos, de_leilao=False, prefixo='c'):
    return [
        {
            'titulo': f'{prefixo}{i}',
            'preco': p,
            'link': f'https://x.test/{prefixo}{i}',
            'de_leilao': de_leilao,
        }
        for i, p in enumerate(precos)
    ]


def _base(**k):
    padrao = {'anuncios': _anuncios(COMUNS), 'pares': [], 'perfil': 'Desconto – Carro limpo', 'exposicao': ''}
    padrao.update(k)
    return dominio.base_de_preco(caindo=padrao.pop('caindo', False), premissas=PREMISSAS, **padrao)


def test_sem_anuncio_de_leilao_estima_pelo_comum_menos_o_perfil():
    b = _base()
    assert b['etiqueta'] == 'Estimado' and b['desconto'] == pytest.approx(0.20)
    assert b['precos'] == pytest.approx([24000, 25600, 27200, 28800, 30400])


def test_concorrencia_dos_chineses_e_preco_caindo_somam_ao_desconto():
    b = _base(perfil='Desconto – Defeito mecânico/elétrico', exposicao='Alta', caindo=True)
    assert b['desconto'] == pytest.approx(0.30 + 0.05 + 0.03)
    assert 'concorrência dos chineses' in b['explicacao'] and 'caindo' in b['explicacao']
    assert _base(exposicao='Média')['desconto'] == pytest.approx(0.22)


def test_com_anuncios_de_leilao_suficientes_usa_direto():
    leilao = [25000, 26000, 27000, 28000, 29000]
    b = _base(anuncios=_anuncios(COMUNS) + _anuncios(leilao, True, 'l'))
    assert b['etiqueta'] == 'Medido' and b['precos'] == leilao and b['desconto'] is None


def test_pares_medem_quanto_o_leilao_derruba():
    anuncios = _anuncios([40000]) + _anuncios([30000], True, 'l')
    b = _base(anuncios=anuncios, pares=[{'comum': 'https://x.test/c0', 'leilao': 'https://x.test/l0'}])
    assert b['etiqueta'] == 'Medido por pares' and b['desconto'] == pytest.approx(0.25)


def test_preco_absurdo_fica_de_fora():
    b = _base(anuncios=_anuncios([*COMUNS, 3000, 150000]))
    assert len(b['precos']) == 5


def test_relatorio_antigo_usa_o_mercado_do_painel():
    b = _base(anuncios=None, painel={'comum': {'mediana': Decimal(40000)}, 'leilao': None})
    assert b['etiqueta'] == 'Estimado' and b['precos'] == pytest.approx([32000])
    assert _base(anuncios=None, painel={}) is None


def test_repasse_nunca_empata_com_vender_logo():
    """anúncios de preço parecido (C3 2015 do Freitas 04/12): o repasse ficava igual ao "vender logo"."""
    f = dominio.faixas_de_revenda(
        precos=[p * 0.8 for p in (28900, 30000, 35900, 36850, 36900, 39900, 39900)],
        premissas=PREMISSAS,
        comissao_pct=5,
        taxa=2940,
        lance_atual=20500,
        lance_max=None,
    )
    revendas = [x['revenda'] for x in f]
    assert revendas == sorted(revendas, reverse=True) and len(set(revendas)) == 4
    # vender logo = P25 − 8% ≈ 24.300; repasse = 7% abaixo dele (15% − 8%) ≈ 22.600
    assert revendas[2:] == [24300, 22600]
    cortes = dominio.cortes_de_lance(f, lucro_pct=10, comissao_pct=5, taxa=2940)
    assert cortes['otimo'] < cortes['bom'] < cortes['apertado']


def test_quatro_faixas_sobra_e_lance_para_empatar():
    f = dominio.faixas_de_revenda(
        precos=[24000, 25600, 27200, 28800, 30400],
        premissas=PREMISSAS,
        comissao_pct=5,
        taxa=850,
        lance_atual=20000,
        lance_max=24000,
    )
    assert [x['chave'] for x in f] == ['otima', 'boa', 'apertada', 'no_limite']
    # P75 − 2%, P50 − 5%, P25 − 8%, P50 − 15% (nunca acima da apertada); arredonda na centena
    assert [x['revenda'] for x in f] == [28200, 25800, 23600, 23100]
    # total pago no lance atual = 20.000 + 5% + 850 = 21.850
    assert [x['sobra_atual'] for x in f] == [6350, 3950, 1750, 1250]
    # no máximo = 24.000 + 1.200 + 850 = 26.050
    assert [x['sobra_max'] for x in f] == [2150, -250, -2450, -2950]
    assert f[0]['empata'] == pytest.approx((28200 - 850) / 1.05, abs=0.01)
    assert dominio.so_otima_sobra(f, usar_atual=False) is True
    assert dominio.so_otima_sobra(f, usar_atual=True) is False


# ── de ponta a ponta: a IA devolve anúncios, o relatório mostra as faixas ──


class AnalistaV2:
    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        AnalistaV2.recebido = lote
        yield Resultado(
            (Achado('bom', 'ok', ''),),
            None,
            None,
            0,
            'teste',
            parecer={
                'veredito': 'Com cuidado',
                'nota': {'valor': 6, 'descontos': ['-2: frente batida (foto 3)']},
                'resumo': 'ok',
                'origem': {
                    'tipo': 'seguradora',
                    'monta': 'pequena',
                    'alertas': ['Chassi remarcado'],
                    'certeza': 'provável',
                },
                'documento': {'tem_documento': True, 'debitos_quem_paga': 'comprador'},
                'mercado': {'anuncios': _anuncios(COMUNS), 'pares': [], 'tendencia_preco': 'caindo'},
                'faixa_esperada': {'faixa': 'boa', 'por_que': 'monta pequena'},
                'pecas': [{'peca': 'farol', 'confirmado': True, 'preco_min': 400, 'preco_max': 600}],
                'analise': {'perfil_desconto': 'Desconto – Carro limpo', 'exposicao_chineses': 'Média'},
            },
        )


@pytest.fixture
def equipe(client, nova_pessoa, settings):
    settings.IA_ANALISTA = f'{__name__}.AnalistaV2'
    p = nova_pessoa('chefe')
    p.is_staff = True
    p.save()
    client.force_login(p)
    return client


def test_relatorio_traz_as_faixas_e_a_premissa_muda_a_conta(
    equipe, leilao, django_capture_on_commit_callbacks
):
    lote = leilao.lotes.get(numero=29)
    lote.lance_inicial = Decimal(20000)
    lote.save()
    with django_capture_on_commit_callbacks(execute=True):
        assert equipe.post(f'/api/relatorios/{lote.id}/pedir').status_code == 200
    # o pedido v2 recebe a cidade e o mínimo de anúncios das premissas, e a comissão do leilão
    assert AnalistaV2.recebido.cidade == 'RJ' and AnalistaV2.recebido.min_anuncios == 5
    assert AnalistaV2.recebido.comissao_pct == 5

    r = equipe.get(f'/api/relatorios/{lote.id}').json()
    rv = r['revenda']
    assert rv['etiqueta'] == 'Estimado'
    assert rv['desconto'] == pytest.approx(0.20 + 0.02 + 0.03)  # limpo + chineses média + caindo
    assert rv['faixa_ia'] == 'boa' and rv['faixa_ia_por_que'] == 'monta pequena'
    assert rv['total_atual'] == 21850 and rv['lance_max'] is None
    assert rv['conserto'] == {'pecas_min': 400, 'pecas_max': 600, 'texto': ''}  # fora da conta
    assert len(rv['anuncios']) == 5
    assert r['parecer']['nota'] == 6 and r['parecer']['nota_descontos'] == ['-2: frente batida (foto 3)']
    assert {
        'grupo': 'Origem',
        'texto': 'Veio de seguradora, pequena monta.',
        'base': '',
        'certeza': 'provável',
    } in r['parecer']['fatos']
    boa_antes = rv['faixas'][1]['revenda']

    corpo = equipe.get('/api/configuracoes/revenda').json()
    corpo['neg_boa'] = 10
    assert (
        equipe.put(
            '/api/configuracoes/revenda', json.dumps(corpo), content_type='application/json'
        ).status_code
        == 200
    )
    depois = equipe.get(f'/api/relatorios/{lote.id}').json()['revenda']['faixas'][1]['revenda']
    assert depois < boa_antes


def test_premissas_so_a_equipe_e_com_limites(client, nova_pessoa, db):
    client.force_login(nova_pessoa('ana'))
    assert client.get('/api/configuracoes/revenda').status_code == 403
    chefe = nova_pessoa('chefe')
    chefe.is_staff = True
    chefe.save()
    client.force_login(chefe)
    corpo = client.get('/api/configuracoes/revenda').json()
    assert corpo['desconto_limpo'] == 20 and corpo['cidade'] == 'RJ' and corpo['neg_limite'] == 15
    corpo['desconto_limpo'] = 120
    r = client.put('/api/configuracoes/revenda', json.dumps(corpo), content_type='application/json')
    assert r.status_code == 400


# ── calculadora ao vivo: faixas de LANCE com lucro mínimo ──


def test_faixas_de_lance_garantem_o_lucro_minimo():
    faixas = [
        {'chave': 'otima', 'revenda': 28200, 'como': '', 'prazo': ''},
        {'chave': 'boa', 'revenda': 25800, 'como': '', 'prazo': ''},
        {'chave': 'apertada', 'revenda': 23600, 'como': '', 'prazo': ''},
        {'chave': 'no_limite', 'revenda': 23100, 'como': '', 'prazo': ''},
    ]
    c = dominio.cortes_de_lance(faixas, lucro_pct=10, comissao_pct=5, taxa=850)
    # (revenda × 90% − taxa) ÷ 1,05, para baixo: no limite → ótimo, apertada → bom, ótima → apertado
    assert c == {'otimo': 18990, 'bom': 19419, 'apertado': 23361}
    assert [dominio.zona(x, c) for x in (18990, 19000, 23000, 23362)] == [
        'otimo',
        'bom',
        'apertado',
        'ultrapassou',
    ]
    s = dominio.simular(19000, faixas, c, comissao_pct=5, taxa=850)
    assert s['total'] == 20800 and s['zona'] == 'bom'
    assert s['comissao'] == 950 and s['taxa'] == 850  # 19.000 + 950 + 850 = 20.800, a conta que a tela mostra
    assert [v['chave'] for v in s['vendas']] == ['no_limite', 'apertada', 'boa', 'otima']  # do mais rápido
    assert s['vendas'][0]['sobra'] == 2300


def test_calculadora_ao_vivo_sem_e_com_relatorio(equipe, client, leilao, django_capture_on_commit_callbacks):
    lote = leilao.lotes.get(numero=29)
    assert client.get(f'/api/relatorios/revenda/{lote.id}').json()['revenda'] is None  # sem preço de mercado
    with django_capture_on_commit_callbacks(execute=True):
        equipe.post(f'/api/relatorios/{lote.id}/pedir')
    rv = equipe.get(f'/api/relatorios/revenda/{lote.id}?lance=21000').json()['revenda']
    assert rv['simulacao']['total'] == 21000 * 1.05 + 850
    assert rv['simulacao']['zona'] in {'otimo', 'bom', 'apertado', 'ultrapassou'}
    # comum: mediana dos 5 anúncios = 34.000; o de leilão precisa sair 25% abaixo (limpo + chineses + caindo)
    assert rv['comum']['mediana'] == 34000 and rv['preco_alvo'] == 25500
    assert rv['vantagem'] == 8500 and rv['vantagem_pct'] == 25
    assert rv['lucro_minimo_pct'] == 10 and set(rv['cortes']) == {'otimo', 'bom', 'apertado'}
