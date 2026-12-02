"""Preço de mercado (OLX). Amostra: anúncios reais da busca "chevrolet tracker 2022" no RJ (02/12/2026);
os três últimos "de leilão" e o Onix foram acrescentados para testar a separação."""
import json, os, threading, urllib.request
import pytest

from conftest import D, FichaFalsa, LeitorFalso, VideoFalso
from app.montagem import App
from app.dominio.mercado import resumo_olx, de_leilao

ADS = json.load(open(os.path.join(D, 'testes', 'olx', 'tracker_2022.json'), encoding='utf-8'))

def test_mediana_do_mesmo_modelo_motor_e_ano():
    r = resumo_olx(ADS, 'Tracker 1.0 Turbo 12V Flex Aut.', 2022)
    assert r['olx_n'] == 9                                   # só 1.0 (o lote é 1.0), sem os de leilão, sem o Onix
    assert 80000 <= r['olx_mediana'] <= 86000                 # o anúncio de R$ 219 mil e o de R$ 50 mil não puxam
    assert r['olx_exemplo'].startswith('R$ ')

def test_anuncios_de_carro_de_leilao_separados():
    assert de_leilao('Tracker 2022 recuperado de leilão') and de_leilao('sinistro pequena monta') and not de_leilao('Tracker LT 2022')
    r = resumo_olx(ADS, 'Tracker 1.0 Turbo 12V Flex Aut.', 2022, so_leilao=True)
    assert r['olx_n'] == 3 and r['olx_mediana'] == 66000

def test_sem_anuncio_igual():
    assert resumo_olx(ADS, 'Onix Plus 1.0', 2019) is None

def _app(tmp_path):
    a = App(banco=str(tmp_path / 'm.db'), leiloeiro=FichaFalsa(), video=VideoFalso(), leitor=LeitorFalso(), ia_ligada=False)
    a.importar.importar(8204, offline=True, log=lambda *x: None)
    return a

def test_ponte_olx_grava_os_dois_precos(tmp_path):
    a = _app(tmp_path)
    a.analise.gravar(8204, 34, {'carro': 'Tracker 1.0 Turbo 12V Flex Aut.'}, origem='manual')
    a.repos.lotes.salvar_lotes(8204, [dict(lote=34, titulo='CHEV/TRACKER', ano='2022/2022', status='ABERTO', valor=0)])
    r = a.mercado.receber(8204, 34, ADS, 'https://www.olx.com.br/...')
    assert r['comum']['olx_n'] == 9 and r['leilao']['olx_n'] == 3
    m = a.mercado.do_leilao(8204)[34]
    assert m['comum']['mediana'] == r['comum']['olx_mediana'] and m['leilao']['mediana'] == 66000
    an = a.analise.ler(8204, 34)
    assert an['olx_mediana'] == r['comum']['olx_mediana'] and an['olx_n'] == 9 and an['origem'] == 'manual'   # colunas da planilha
    with pytest.raises(ValueError): a.mercado.receber(8204, 999, ADS)

def test_http_ponte_olx_so_aceita_a_olx(tmp_path):
    from http.server import ThreadingHTTPServer
    from app.http.servidor import criar_handler
    a = _app(tmp_path)
    a.repos.lotes.salvar_lotes(8204, [dict(lote=34, titulo='CHEV/TRACKER', ano='2022/2022', status='ABERTO', valor=0)])
    a.analise.gravar(8204, 34, {'carro': 'Tracker 1.0 Turbo 12V Flex Aut.'}, origem='manual')
    s = ThreadingHTTPServer(('127.0.0.1', 0), criar_handler(a)); threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{s.server_address[1]}'
    try:
        corpo = json.dumps({'leilao': 8204, 'lote': 34, 'anuncios': ADS}).encode()
        r = urllib.request.urlopen(urllib.request.Request(base + '/api/ponte/olx', data=corpo, method='POST', headers={'Origin': 'https://www.olx.com.br'}), timeout=10)
        assert r.headers['Access-Control-Allow-Origin'] == 'https://www.olx.com.br' and json.loads(r.read())['ok']
        r = urllib.request.urlopen(urllib.request.Request(base + '/api/ponte/olx', data=corpo, method='POST', headers={'Origin': 'https://leilao.sodresantoro.com.br'}), timeout=10)
        assert r.headers.get('Access-Control-Allow-Origin') is None        # cada ponte só aceita o seu site
        t = json.loads(urllib.request.urlopen(base + '/api/analise/tabela?leilao=8204', timeout=10).read())
        assert next(l for l in t['lotes'] if l['lote'] == 34)['mercado']['comum']['n']
    finally:
        s.shutdown()

class IAFalsa:
    """porta AnalistaIA com pesquisa de preço (sem internet, sem custo)."""
    nome = 'ia-falsa'
    def __init__(self): self.pedidos = []
    def pesquisar_precos(self, carro, ano):
        self.pedidos.append((carro, ano))
        return [dict(titulo='Tracker LT 1.0 Turbo', preco=84000, km=50000, link='https://x/1', de_leilao=False),
                dict(titulo='Tracker LTZ 1.0 Turbo', preco=88000, km=40000, link='https://x/2', de_leilao=False),
                dict(titulo='Tracker 1.0 Turbo recuperado', preco=65000, km=70000, link='https://x/3', de_leilao=True)]

def test_botao_pedir_preco_a_ia(tmp_path):
    import time
    ia = IAFalsa()
    a = App(banco=str(tmp_path / 'i.db'), leiloeiro=FichaFalsa(), video=VideoFalso(), leitor=LeitorFalso(), ia=ia, ia_ligada=False)
    a.importar.importar(8204, offline=True, log=lambda *x: None)
    a.repos.lotes.salvar_lotes(8204, [dict(lote=34, titulo='CHEV/TRACKER', ano='2022/2022', status='ABERTO', valor=0)])
    a.analise.gravar(8204, 34, {'carro': 'Tracker 1.0 Turbo 12V Flex Aut.'}, origem='manual')
    assert not ia.pedidos                                    # nada dispara sozinho
    st = a.mercado.pedir_ia(8204, 34)
    for _ in range(100):
        if st['estado'] != 'pesquisando': break
        time.sleep(0.05)
    assert st['estado'] == 'pronto' and ia.pedidos == [('Chevrolet Tracker 1.0 Turbo 12V Flex Aut.', 2022)]
    m = a.mercado.do_leilao(8204)[34]
    assert m['comum']['mediana'] == 86000 and m['comum']['n'] == 2 and 'leilao' not in m     # a IA não dá preço "de leilão"
    assert a.mercado.situacao(8204)[34]['estado'] == 'pronto'

def test_resultado_com_menos_anuncios_nao_apaga_o_melhor(tmp_path):
    a = _app(tmp_path)
    a.repos.lotes.salvar_lotes(8204, [dict(lote=34, titulo='CHEV/TRACKER', ano='2022/2022', status='ABERTO', valor=0)])
    a.analise.gravar(8204, 34, {'carro': 'Tracker 1.0 Turbo 12V Flex Aut.'}, origem='manual')
    a.mercado.receber(8204, 34, ADS, 'olx')                                   # 9 anúncios
    a.mercado.receber(8204, 34, [dict(titulo='Tracker 1.0 Turbo 2022', preco=113390)], 'ia')   # 1 anúncio
    m = a.mercado.do_leilao(8204)[34]['comum']
    assert m['n'] == 9 and a.analise.ler(8204, 34)['olx_n'] == 9


def test_busca_com_filtro_de_leilao_da_olx_conta_todos_como_leilao(tmp_path):
    a = _app(tmp_path)
    a.repos.lotes.salvar_lotes(8204, [dict(lote=34, titulo='CHEV/TRACKER', ano='2022/2022', status='ABERTO', valor=0)])
    a.analise.gravar(8204, 34, {'carro': 'Tracker 1.0 Turbo 12V Flex Aut.'}, origem='manual')
    ads = [dict(titulo=f'Chevrolet Tracker 1.0 Turbo 2022 LT', preco=p) for p in (60000, 62000, 64000)]
    r = a.mercado.receber(8204, 34, ads, 'https://www.olx.com.br/autos-e-pecas/carros-vans-e-utilitarios/estado-rj?q=tracker&doc=3')
    m = a.mercado.do_leilao(8204)[34]
    assert r['comum'] is None and m['leilao']['mediana'] == 62000 and m['leilao']['n'] == 3 and 'comum' not in m
