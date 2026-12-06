"""Preço das peças pela ponte do Chrome (o Mercado Livre bloqueia a IA): o sistema abre a busca no Chrome do
comprador e o Tampermonkey devolve os anúncios."""

import re
from collections.abc import Iterator

import pytest
from django.test import Client

from modulos.relatorios import dominio
from modulos.relatorios.models import BuscaPeca, Relatorio
from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, Resultado

PARECER = {
    'veredito': 'Com cuidado',
    'resumo': 'teste',
    'pecas': [
        {
            'peca': 'Farol dianteiro esquerdo',
            'confirmado': True,
            'busca': 'farol esquerdo c3 2015',
            'preco_min': None,
            'preco_max': None,
            'link': None,
        },
        {
            'peca': 'Grade do para-choque',
            'confirmado': True,
            'preco_min': 80,
            'preco_max': 120,
            'link': 'https://produto.mercadolivre.com.br/MLB-1',
        },
    ],
    'custo_reparo_estimado': 'peças + mão de obra R$ 200 a 400',
}


class AnalistaComPeca:
    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        yield Andamento(passo=1, total=1, agora='Olhando a foto 1 de 1')
        yield Resultado((Achado('aviso', 'x', ''),), None, None, 0, 'teste', parecer=PARECER)


ABERTOS: list[str] = []


class ChromeQueResponde:
    """faz o papel do Chrome + Tampermonkey: lê o token do endereço e devolve anúncios pela rota da ponte."""

    def abrir(self, url: str) -> bool:
        ABERTOS.append(url)
        token = re.search(r'#sistema-ml=([0-9a-f]+)-\d+', url).group(1)
        anuncios = [
            {'titulo': 'Farol C3 2013 a 2016 esquerdo', 'preco': 350, 'link': 'https://ml/MLB-2'},
            {'titulo': 'Farol C3 lado esquerdo', 'preco': 290.5, 'link': 'https://ml/MLB-3'},
            {'titulo': 'Lâmpada H4 par', 'preco': 25, 'link': 'https://ml/MLB-4'},  # acessório: fora
            {'titulo': 'Farol C3 original', 'preco': 520, 'link': 'https://ml/MLB-5'},
        ]
        r = Client().post(
            '/api/relatorios/ponte/mercado-livre', {'token': token, 'anuncios': anuncios}, 'application/json'
        )
        assert r.status_code == 200, r.content
        return True


class ChromeCalado:
    def abrir(self, url: str) -> bool:
        ABERTOS.append(url)
        return True


@pytest.fixture
def gerar(client, django_capture_on_commit_callbacks, settings, lote, nova_pessoa):
    settings.IA_ANALISTA = 'modulos.relatorios.tests.test_pecas_ponte.AnalistaComPeca'
    settings.PONTE_ESPERA_S = 1
    ABERTOS.clear()

    def _gerar():
        client.force_login(nova_pessoa('ana', relatorios=1))
        with django_capture_on_commit_callbacks(execute=True):
            client.post(f'/api/relatorios/{lote.id}/pedir')
        return Relatorio.objects.get(lote=lote)

    return _gerar


def test_peca_sem_preco_busca_pelo_chrome_e_volta_com_preco_e_link(gerar, settings):
    settings.NAVEGADOR_PONTE = 'modulos.relatorios.tests.test_pecas_ponte.ChromeQueResponde'
    rel = gerar()
    assert rel.estado == 'pronto'
    # só a peça sem preço foi buscada, com o texto que a IA pesquisou
    assert len(ABERTOS) == 1
    assert ABERTOS[0].startswith('https://lista.mercadolivre.com.br/farol-esquerdo-c3-2015#sistema-ml=')
    farol, grade = rel.conteudo['parecer']['pecas']
    assert (farol['preco_min'], farol['preco_max'], farol['link']) == (290.5, 520, 'https://ml/MLB-3')
    assert 'conferir compatibilidade' in farol['obs']
    assert grade['preco_min'] == 80 and 'obs' not in grade
    # os achados saem de novo com o preço
    assert any('R$ 290 a R$ 520' in a['detalhe'] for a in rel.conteudo['achados'])
    assert 'Preço no Mercado Livre pelo seu Chrome: Farol dianteiro esquerdo (1 de 1)' in rel.etapas


def test_ponte_que_nao_responde_nao_trava_a_analise(gerar, settings):
    settings.NAVEGADOR_PONTE = 'modulos.relatorios.tests.test_pecas_ponte.ChromeCalado'
    rel = gerar()
    assert rel.estado == 'pronto'
    farol = rel.conteudo['parecer']['pecas'][0]
    assert farol['preco_min'] is None
    assert 'ponte do Chrome não respondeu' in farol['obs']


def test_sem_chrome_configurado_fica_como_a_ia_deixou(gerar):
    rel = gerar()  # nos testes NAVEGADOR_PONTE = ''
    assert rel.conteudo['parecer']['pecas'] == PARECER['pecas']
    assert not BuscaPeca.objects.exists()


@pytest.mark.django_db
def test_ponte_so_aceita_busca_aberta_pelo_sistema():
    r = Client().post(
        '/api/relatorios/ponte/mercado-livre', {'token': 'abc', 'anuncios': []}, 'application/json'
    )
    assert r.status_code == 404
    assert r.json()['codigo'] == 'busca_desconhecida'


def test_preco_da_peca_tira_acessorio_e_pega_o_mais_barato():
    achado = dominio.preco_da_peca(
        [
            {'titulo': 'a', 'preco': 400, 'link': 'l1'},
            {'titulo': 'b', 'preco': 30, 'link': 'l2'},  # menos de 1/3 da mediana
            {'titulo': 'c', 'preco': 380, 'link': 'l3'},
            {'titulo': 'd', 'preco': 5000, 'link': 'l4'},  # mais de 3x
            {'titulo': 'e', 'preco': None, 'link': 'l5'},
        ]
    )
    assert achado == {'preco_min': 380, 'preco_max': 400, 'link': 'l3', 'anuncios_ml': 2}
    assert dominio.preco_da_peca([]) is None


def test_conserto_em_branco_vira_aviso():
    assert dominio.pecas_sem_pesquisa({'pecas': [], 'custo_reparo_estimado': 'Não estimável'})
    assert not dominio.pecas_sem_pesquisa(
        {'pecas': [], 'custo_reparo_estimado': 'Sem dano visível nas fotos'}
    )
    assert not dominio.pecas_sem_pesquisa({'custo_reparo_estimado': ''})  # análise antiga, sem o campo
    titulos = [a['titulo'] for a in dominio.achados_do_parecer({'pecas': [], 'custo_reparo_estimado': 'x'})]
    assert 'Conserto sem pesquisa de peças' in titulos
