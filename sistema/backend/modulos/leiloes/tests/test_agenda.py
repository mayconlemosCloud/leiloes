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


class BancoComFotos:
    """painel atual de mentirinha: já baixou as 2 fotos do site deste lote."""

    def fotos_do_lote(self, painel_id, numero):
        return ['C:/painel/fotos/1.jpg', 'C:/painel/fotos/2.jpg']


def test_fotos_do_painel_nao_vao_em_dobro_para_a_ia(lote, settings):
    """06/12: o lote 561 mandava 30 fotos para a IA (15 links do site + as mesmas 15 baixadas pelo painel)."""
    from modulos.leiloes import api

    settings.BANCO_ANTERIOR = f'{__name__}.BancoComFotos'
    lote.leilao.painel_id = 8220
    lote.leilao.save()
    do_site = ('https://site/1.jpg', 'https://site/2.jpg')
    subida_aqui = 'C:/midia/colada.jpg'
    assert api.fotos_para_analise(lote.id, (*do_site, subida_aqui)) == (
        'C:/painel/fotos/1.jpg',
        'C:/painel/fotos/2.jpg',
        subida_aqui,
    )
    lote.leilao.painel_id = None
    lote.leilao.save()
    assert api.fotos_para_analise(lote.id, do_site) == do_site
