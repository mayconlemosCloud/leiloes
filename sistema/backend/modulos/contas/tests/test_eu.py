import pytest


@pytest.mark.django_db
def test_quem_nao_entrou(client):
    eu = client.get('/api/contas/eu')
    assert eu.json()['logado'] is False
    assert 'csrftoken' in eu.cookies  # a tela precisa dele para os POSTs


def test_quem_entrou_ve_saldo_e_canal_pessoal(client, nova_pessoa):
    ana = nova_pessoa('ana', relatorios=3)
    client.force_login(ana)
    eu = client.get('/api/contas/eu').json()
    assert (eu['logado'], eu['saldo'], eu['canal_pessoal']) == (True, 3, f'pessoal:#{ana.pk}')


def test_entrar_e_sair(client, nova_pessoa):
    ana = nova_pessoa('ana', relatorios=1)
    ana.set_password('senha-de-teste')
    ana.save()

    errado = client.post(
        '/api/contas/entrar', {'usuario': 'ana', 'senha': 'outra'}, content_type='application/json'
    )
    assert (errado.status_code, errado.json()['codigo']) == (401, 'login_invalido')

    certo = client.post(
        '/api/contas/entrar', {'usuario': 'ana', 'senha': 'senha-de-teste'}, content_type='application/json'
    )
    assert certo.json()['logado'] is True
    assert client.get('/api/contas/eu').json()['saldo'] == 1

    client.post('/api/contas/sair')
    assert client.get('/api/contas/eu').json()['logado'] is False


@pytest.mark.django_db
def test_entrar_exige_o_cookie_de_protecao():
    from django.test import Client

    navegador = Client(enforce_csrf_checks=True)
    sem_cookie = navegador.post(
        '/api/contas/entrar', {'usuario': 'x', 'senha': 'y'}, content_type='application/json'
    )
    assert sem_cookie.status_code == 403
