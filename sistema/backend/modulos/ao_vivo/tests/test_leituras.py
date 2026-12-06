import pytest


def enviar(client, leilao, chave='chave-de-teste', **dado):
    return client.post(
        f'/api/ao-vivo/{leilao.id}/leituras',
        data=dado,
        content_type='application/json',
        headers={'X-Leitor-Chave': chave},
    )


def test_sem_a_chave_do_leitor_ninguem_grava(client, leilao):
    assert enviar(client, leilao, chave='errada', lote=28, lance=1000).status_code == 401


def test_leitura_de_leilao_que_nao_existe(client, db):
    resposta = client.post(
        '/api/ao-vivo/999/leituras',
        data={'lote': 1},
        content_type='application/json',
        headers={'X-Leitor-Chave': 'chave-de-teste'},
    )
    assert resposta.status_code == 404
    assert resposta.json()['codigo'] == 'leilao_inexistente'


def test_duas_leituras_confirmam_o_lote_e_o_pagaria_sai_pronto(
    client, leilao, mensagens, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        primeira = enviar(client, leilao, lote=28, lance=9000).json()
        placar = enviar(client, leilao, lote=28, lance=12800).json()

    assert primeira['lote_numero'] is None  # uma leitura só ainda não troca o placar
    assert placar['lote_numero'] == 28
    assert placar['titulo'] == 'Honda PCX 160'
    assert placar['lance'] == 12800
    assert placar['pagaria'] == 14290  # 12.800 + 5% + 850
    # as parcelas vão prontas para a tela explicar o número
    assert (placar['comissao_pct'], placar['comissao'], placar['taxa']) == (5, 640, 850)
    assert placar['versao'] == 2
    # o tempo real leva exatamente o mesmo que a API devolveu
    assert mensagens[-1] == (f'ao_vivo:leilao_{leilao.id}', placar)


def test_leitura_errada_do_ocr_nao_troca_o_carro(client, leilao):
    enviar(client, leilao, lote=28, lance=12000)
    enviar(client, leilao, lote=28, lance=12800)
    placar = enviar(client, leilao, lote=29, lance=99000).json()
    assert placar['lote_numero'] == 28
    assert placar['lance'] == 12800  # o lance lido junto com o lote errado é ignorado


@pytest.mark.django_db
def test_quem_abre_a_tela_recebe_o_placar_atual(client, leilao):
    vazio = client.get(f'/api/ao-vivo/{leilao.id}/placar').json()
    assert vazio['versao'] == 0
    assert vazio['canal'] == f'ao_vivo:leilao_{leilao.id}'
