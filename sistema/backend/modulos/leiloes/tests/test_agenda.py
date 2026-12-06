def test_agenda_em_ordem_do_leilao(client, leilao):
    agenda = client.get(f'/api/leiloes/{leilao.id}/agenda').json()
    assert [lote['numero'] for lote in agenda['lotes']] == [28, 29]
    assert agenda['lotes'][1]['fipe'] == 47526
    assert not any(lote['favorito'] for lote in agenda['lotes'])


def test_lista_de_leiloes(client, leilao):
    assert client.get('/api/leiloes/').json() == [
        {
            'id': leilao.id,
            'leiloeiro': 'Freitas',
            'codigo': '8220',
            'nome': leilao.nome,
            'inicio': None,
            'lotes': 2,
        }
    ]


def test_favoritar_precisa_entrar(client, lote):
    assert client.post(f'/api/leiloes/lotes/{lote.id}/favorito').status_code == 401


def test_favoritar_marca_e_desmarca(client, leilao, lote, nova_pessoa):
    client.force_login(nova_pessoa())
    assert client.post(f'/api/leiloes/lotes/{lote.id}/favorito').json()['favorito'] is True
    agenda = client.get(f'/api/leiloes/{leilao.id}/agenda').json()
    assert agenda['lotes'][0]['favorito'] is True
    assert client.post(f'/api/leiloes/lotes/{lote.id}/favorito').json()['favorito'] is False


def test_agenda_de_leilao_que_nao_existe(client, db):
    assert client.get('/api/leiloes/999/agenda').status_code == 404
