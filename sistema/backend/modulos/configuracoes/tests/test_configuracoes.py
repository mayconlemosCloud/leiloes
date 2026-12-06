import json

import pytest

from modulos.configuracoes import api as configuracoes


class Falso:
    """adaptador de mentirinha só para o teste: guarda o modelo e a chave que recebeu."""

    @staticmethod
    def situacao(chave=''):
        return 'pronto' if chave else 'sem chave'

    @staticmethod
    def modelos(chave=''):
        return [{'id': 'm1', 'nome': 'Modelo 1', 'obs': chave[-2:]}]

    def __init__(self, modelo='', chave=''):
        self.modelo, self.chave = modelo, chave


PROVEDORES = {
    'pc': {'nome': 'No PC', 'explicacao': '', 'analista': f'{__name__}.Falso', 'precos': f'{__name__}.Falso'},
    'chave': {
        'nome': 'Com chave',
        'explicacao': '',
        'precisa_chave': True,
        'analista': f'{__name__}.Falso',
        'precos': f'{__name__}.Falso',
    },
}


@pytest.fixture
def equipe(client, nova_pessoa, settings):
    settings.IA_PROVEDORES = PROVEDORES
    settings.IA_ANALISTA = ''
    settings.PESQUISA_PRECOS = ''
    p = nova_pessoa('chefe')
    p.is_staff = True
    p.save()
    client.force_login(p)
    return client


def _put(client, **corpo):
    return client.put('/api/configuracoes/ia', json.dumps(corpo), content_type='application/json')


def test_so_a_equipe_ve(client, nova_pessoa):
    client.force_login(nova_pessoa('ana'))
    assert client.get('/api/configuracoes/ia').status_code == 403


def test_escolhe_ia_e_modelo_e_a_analise_usa(equipe):
    r = equipe.get('/api/configuracoes/ia').json()
    assert r['provedor'] == 'pc' and [p['id'] for p in r['provedores']] == ['pc', 'chave']

    r = _put(equipe, provedor='chave', modelo='m1', chave='sk-segredo-1234')
    assert r.status_code == 200
    assert r.json()['chave'] == '…1234'  # a chave inteira nunca volta para a tela
    assert 'sk-segredo' not in r.content.decode()

    a = configuracoes.analista()
    assert (a.modelo, a.chave) == ('m1', 'sk-segredo-1234')

    _put(equipe, provedor='pc', modelo='')  # sem mandar chave: a guardada fica
    a = configuracoes.analista()
    assert (a.modelo, a.chave) == ('', '')  # quem não precisa de chave não recebe
    assert equipe.get('/api/configuracoes/ia').json()['chave'] == '…1234'


def test_com_chave_sem_chave_recusa(equipe):
    r = _put(equipe, provedor='chave', modelo='m1', chave='')
    assert r.status_code == 400 and r.json()['codigo'] == 'sem_chave'


def test_lista_modelos_com_a_chave_nova(equipe):
    r = equipe.post(
        '/api/configuracoes/ia/modelos', {'provedor': 'chave', 'chave': 'sk-xy'}, 'application/json'
    )
    assert r.json() == [{'id': 'm1', 'nome': 'Modelo 1', 'obs': 'xy', 'padrao': False}]


def test_adaptadores_de_verdade_respondem_situacao_e_modelos(settings):
    """os três provedores configurados de verdade: a tela consegue perguntar a situação de cada um."""
    from django.utils.module_loading import import_string

    for p in settings.IA_PROVEDORES.values():
        for papel in ('analista', 'precos'):
            import_string(p[papel])(modelo='', chave='')
        assert isinstance(import_string(p['analista']).situacao(''), str)
    assert import_string(settings.IA_PROVEDORES['claude']['analista']).modelos('')[0]['id'] == 'sonnet'
