import re
"""Testes dos casos de uso com adaptadores falsos (sem internet, sem OCR, sem IA)."""
import json, threading, time, urllib.request
import pytest

from conftest import VIDEO, FichaFalsa, LeitorFalso, VideoFalso, _leit
from app.montagem import App
from app.dominio import links
from app.dominio import analise as regra


def novo_app(tmp_path, **k):
    k.setdefault('leiloeiro', FichaFalsa()); k.setdefault('video', VideoFalso()); k.setdefault('leitor', LeitorFalso())
    return App(banco=str(tmp_path / 'c.db'), ia_ligada=False, **k)

# ---------------- assistente: abrir o vídeo de um leilão ----------------
def test_sugere_o_leilao_pela_data_do_titulo(tmp_path):
    a = novo_app(tmp_path); a.importar.semear()
    r = a.abrir.conferir('https://youtu.be/SbFwu4NrExw')
    assert r['video'] == VIDEO and r['sugerido'] == 8204             # 8204 já tem esse vídeo gravado
    a2 = App(banco=str(tmp_path / 'd.db'), leiloeiro=FichaFalsa(), video=VideoFalso(titulo='Leilão de veículos 01/12/2026'), leitor=LeitorFalso())
    a2.importar.semear()
    assert a2.abrir.conferir('https://www.youtube.com/live/AAAAAAAAAAA')['sugerido'] == 8208
    assert 'erro' in a2.abrir.conferir('https://exemplo.com/sem-video')

def test_data_do_titulo():
    assert links.data_do_titulo('LEILÃO FREITAS - 30/11/2026 - BRADESCO') == '2026-11-30'
    assert links.data_do_titulo('sem data') is None
    assert links.sugerir_leilao('x 02/12/2026', [{'id': 1, 'data': '2026-12-02'}, {'id': 2, 'data': '2026-12-01'}]) == 1
    assert links.sugerir_leilao('x 02/12/2026', [{'id': 1, 'data': '2026-12-02'}, {'id': 3, 'data': '2026-12-02'}]) is None   # empate: o usuário escolhe

def test_confirmar_gravacao_liga_video_ao_leilao(tmp_path):
    a = novo_app(tmp_path); a.importar.importar(8204, offline=True, log=lambda *x: None)
    r = a.abrir.confirmar('VIDxxxxxxxx', 8204)
    assert r['leilao'] == 8204 and r['ao_vivo'] is False and not r['importando']
    assert a.repos.leiloes.buscar(8204)['video'] == 'VIDxxxxxxxx' and a.ao_vivo.video is None

def test_confirmar_live_passa_a_tocar_e_ler(tmp_path):
    a = novo_app(tmp_path, video=VideoFalso(ao_vivo=True)); a.importar.importar(8204, offline=True, log=lambda *x: None)
    from app.infra import hls_proxy
    r = a.abrir.confirmar('LIVExxxxxxx', 8204)
    assert r['ao_vivo'] and a.ao_vivo.video == 'LIVExxxxxxx' and hls_proxy.video_atual == 'LIVExxxxxxx'
    a.video.vivo = False                                    # a live acabou
    a.acompanhar.passo_live()
    assert a.ao_vivo.video is None and hls_proxy.video_atual is None

def test_leilao_novo_pelo_link_da_freitas_importa_sozinho(tmp_path):
    a = novo_app(tmp_path)
    r = a.abrir.confirmar('VIDxxxxxxxx', None, 'https://www.freitasleiloeiro.com.br/Leiloes/ListarLotes?LeilaoId=8208&Nome=')
    assert r['leilao'] == 8208
    for _ in range(600):
        if not a.importar.importando(8208): break
        time.sleep(0.1)
    assert a.repos.lotes.titulos(8208) and a.importar.andamento[8208].startswith('pronto')
    assert 'erro' in a.abrir.confirmar('VIDxxxxxxxx', None, 'link sem número')

# ---------------- acompanhar o site (só quando alguém olha a live) ----------------
def test_site_so_e_consultado_com_alguem_olhando(tmp_path):
    f = FichaFalsa()
    a = novo_app(tmp_path, leiloeiro=f, video=VideoFalso(ao_vivo=True)); a.importar.importar(8204, offline=True, log=lambda *x: None)
    f.consultas = 0
    a.acompanhar.passo_site()
    assert f.consultas == 0                                   # ninguém olhando: zero consultas
    a.abrir.confirmar('LIVExxxxxxx', 8204)
    a.repos.leituras.salvar('LIVExxxxxxx', time.time(), dict(_leit(0, 40, 39000), quando=time.time()))
    a.acompanhar.olhando(8204)
    a.acompanhar.passo_site()
    assert f.consultas == 3                                   # lista + lance do lote da tela + o próximo
    assert a.repos.lotes.lote(8204, 40)['valor'] == 41000      # lance do site entra (nunca desce)
    a.acompanhar.passo_site()
    assert f.consultas == 4                                   # lista só a cada 60 s; o próximo lote só a cada 30 s

def test_card_da_live_usa_lance_do_site_quando_maior(tmp_path):
    a = novo_app(tmp_path, video=VideoFalso(ao_vivo=True)); a.importar.importar(8204, offline=True, log=lambda *x: None)
    a.abrir.confirmar('LIVExxxxxxx', 8204)
    a.repos.leituras.salvar('LIVExxxxxxx', time.time(), dict(_leit(0, 40, 39000)))
    a.repos.lotes.lance_site(8204, 40, 42000, time.time())
    c = a.tela.live(8204, aba='A')
    assert c['lote'] == 40 and c['lance'] == 42000 and c['fonte'] == 'site'
    a.ao_vivo.parar()
    assert a.tela.live(8204, aba='A').get('live_acabou')

# ---------------- análise: nada dispara sozinho ----------------
def test_painel_nao_dispara_analise(tmp_path):
    f = FichaFalsa()
    a = novo_app(tmp_path, leiloeiro=f); a.importar.importar(8204, offline=True, log=lambda *x: None)
    from app.http import rotas
    f.consultas = 0
    d = rotas.painel(a, {'leilao': '8204', 'video': VIDEO}, b'')
    assert len(d['lotes']) == 85 and d['gravacao']['duracao'] == 6000 and f.consultas == 0 and not d['ia']
    l = next(x for x in d['lotes'] if x['lote'] == 34)
    assert 'só estimativa: ninguém leu a ficha' in l['alertas']

def test_alertas_de_risco():
    a = regra.alertas(dict(origem='auto', fipe=50000, taxa=None, nota=5, gravidade='Estrutural', perfil_desconto='Desconto – Carro limpo',
                           lance_maximo=40000, status='', documento='sinistro'))
    assert any('taxa' in x for x in a) and any('grave' in x for x in a) and any('sinistro' in x for x in a) and any('75%' in x for x in a)
    assert regra.alertas(dict(origem='planilha', fipe=50000, taxa=2350, nota=8, lance_maximo=30000, perfil_desconto='Desconto – Carro limpo')) == []

# ---------------- HTTP fino (servidor de verdade numa porta livre) ----------------
@pytest.fixture
def servidor(tmp_path):
    from http.server import ThreadingHTTPServer
    from app.http.servidor import criar_handler
    a = novo_app(tmp_path); a.importar.semear(); a.importar.importar(8204, offline=True, log=lambda *x: None)
    s = ThreadingHTTPServer(('127.0.0.1', 0), criar_handler(a))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{s.server_address[1]}', a
    s.shutdown()

def _get(url, metodo='GET', corpo=None):
    r = urllib.request.urlopen(urllib.request.Request(url, data=corpo, method=metodo), timeout=10)
    return r.read(), r.headers.get('Content-Type')

def test_http_paginas_e_api(servidor):
    base, a = servidor
    html, tipo = _get(base + '/')
    assert b'<title>' in html and 'text/html' in tipo
    assert b'<title>' in _get(base + '/analises')[0]
    assert _get(base + '/css/ds.css')[1].startswith('text/css')
    d = json.loads(_get(base + '/api/leiloes')[0])
    assert any(l['id'] == 8204 and l['lotes'] == 85 for l in d['leiloes'])
    v = json.loads(_get(base + '/api/video/conferir?link=https://youtu.be/SbFwu4NrExw')[0])
    assert v['sugerido'] == 8204
    p = json.loads(_get(base + f'/api/painel?leilao=8204&video={VIDEO}')[0])
    assert len(p['lotes']) == 85 and p['comissao'] == 0.05

def test_http_crud_da_analise(servidor):
    base, a = servidor
    r = json.loads(_get(base + '/api/analise?leilao=8204&lote=34&origem=manual&autor=voce', 'POST', json.dumps({'fipe': 30000}).encode())[0])
    assert r['fipe'] == 30000 and r['lance_maximo'] == round((30000 * 0.8 - 2350) / 1.05) and r['origem'] == 'manual'
    r = json.loads(_get(base + '/api/analise?leilao=8204&lote=34&origem=manual', 'POST', json.dumps({'nota': 11}).encode())[0])
    assert 'erro' in r                                        # correção à mão inválida avisa, não quebra
    assert json.loads(_get(base + '/api/analise?leilao=8204&lote=34', 'DELETE')[0])['apagados'] == 1
    t = json.loads(_get(base + '/api/analise/tabela?leilao=8204')[0])
    assert len(t['lotes']) == 85 and next(x for x in t['lotes'] if x['lote'] == 34)['origem'] == 'sem'
    assert json.loads(_get(base + '/api/ia/config')[0])['ligada'] is False     # IA desligada por padrão

def test_freitas_analise_espera_a_vez_no_limite(monkeypatch):
    """limite de 15 consultas/min cheio: o ao vivo desiste na hora; a análise espera a vez em vez de falhar a ficha."""
    import time, pytest
    from app.infra import freitas
    class R:
        def read(self): return b'ok'
    monkeypatch.setattr(freitas.urllib.request, 'urlopen', lambda *a, **k: R())
    monkeypatch.setattr(freitas, '_feitas', freitas.deque([time.time() - 59.0] * freitas.LIMITE_MIN))
    with pytest.raises(freitas.Bloqueado): freitas.pegar('http://x')               # sem esperar: desiste
    t0 = time.time()
    assert freitas.pegar('http://x', esperar=10) == 'ok'                           # esperando: consegue
    assert 0.5 <= time.time() - t0 < 5


def test_fipe_detalhe_traz_codigo_e_mes_para_conferir(app, lotes8204, monkeypatch):
    from app.http import rotas
    r = next(a for a in app.analise.ler(8204) if a.get('modelo_fipe'))
    pedido = {}
    def detalhe(titulo, ano, modelo, veiculo='carro'):
        pedido.update(modelo=modelo)
        return dict(codigo='015064-9', mes='novembro de 2026', marca='X', modelo=modelo, ano=2007, combustivel='Gasolina', valor=1.0)
    monkeypatch.setattr(app.fipe, 'detalhe', detalhe)
    d = rotas.fipe_detalhe(app, {'leilao': '8204', 'lote': str(r['lote'])}, b'')['detalhe']
    assert pedido['modelo'] == r['modelo_fipe'] and re.fullmatch(r'\d{6}-\d', d['codigo'])


def test_atualizar_fipe_refaz_valor_e_lances_com_tabela_nova(app, lotes8204, monkeypatch):
    a = next(x for x in app.analise.ler(8204) if x.get('modelo_fipe') and x.get('fipe'))
    antes = a['lance_maximo']
    monkeypatch.setattr(app.fipe, 'detalhe', lambda t, ano, modelo, veiculo='carro':
                        dict(codigo='1', mes='dezembro de 2026', modelo=modelo, valor=(a['fipe'] + 1000) if modelo == a['modelo_fipe'] else None) if modelo == a['modelo_fipe'] else None)
    c = app.importar.atualizar_fipe(8204, log=lambda *x: None)
    depois = app.analise.ler(8204, a['lote'])
    assert c['mudou'] == 1 and depois['fipe'] == a['fipe'] + 1000 and depois['lance_maximo'] > antes and depois['origem'] == a['origem']


def test_favoritos_marca_desmarca_e_aparece_na_tabela(app, lotes8204):
    from app.http import rotas
    n = app.analise.tabela(8204)[0]['lote']
    assert rotas.favorito(app, {'leilao': '8204', 'lote': str(n), 'sim': '1'}, None)['favorito'] is True
    t = rotas.analise_tabela(app, {'leilao': '8204'}, None)['lotes']
    assert [l['lote'] for l in t if l['favorito']] == [n]
    assert rotas.favorito(app, {'leilao': '8204', 'lote': str(n), 'sim': '0'}, None)['favorito'] is False
    assert 'erro' in rotas.favorito(app, {'leilao': '8204', 'lote': '99999', 'sim': '1'}, None)


def test_parecer_ia_so_no_pedido_e_fica_salvo(app, lotes8204):
    class IAFalsa:
        nome = 'falsa'
        recebeu = None
        def parecer_profundo(self, dados, fotos=()):
            IAFalsa.recebeu = dados
            return {'veredito': 'Com cuidado', 'resumo': 'ok', 'riscos': [{'titulo': 'motor', 'explicacao': 'x', 'custo': 'R$ 5 mil'}]}
    app.parecer_ia.ia = IAFalsa()
    n = app.analise.tabela(8204)[0]['lote']
    assert app.parecer_ia.ler(8204, n)['salvo'] is None                   # nada roda sozinho
    app.parecer_ia.pedir(8204, n)
    for _ in range(50):
        if app.parecer_ia.ler(8204, n)['pedido']['estado'] != 'pensando': break
        time.sleep(0.1)
    s = app.parecer_ia.ler(8204, n)['salvo']
    assert s and s['parecer']['veredito'] == 'Com cuidado' and s['modelo'] == 'falsa'
    assert f'Lote {n}:' in IAFalsa.recebeu and 'lance_maximo' in IAFalsa.recebeu


def test_parecer_ia_favoritos_um_por_vez_na_ordem(app, lotes8204):
    ordem, rodando = [], []
    class IAFalsa:
        nome = 'falsa'
        def parecer_profundo(self, dados, fotos=()):
            rodando.append(1); assert len(rodando) == 1          # nunca dois ao mesmo tempo
            ordem.append(int(dados.split(':', 1)[0].replace('Lote ', '')))
            time.sleep(0.05); rodando.pop()
            return {'veredito': 'Vale disputar', 'resumo': 'ok'}
    app.parecer_ia.ia = IAFalsa()
    ns = [r['lote'] for r in app.analise.tabela(8204)][:3]
    for n in reversed(ns): app.repos.favoritos.marcar(8204, n)
    app.parecer_ia.repo.salvar(8204, ns[1], {'resumo': 'já tinha'}, 'x')      # já feito: é pulado
    f = app.parecer_ia.pedir_lista(8204, app.repos.favoritos.do_leilao(8204))
    assert f['total'] == 2 and f['pulados'] == 1
    for _ in range(100):
        if not f['rodando']: break
        time.sleep(0.05)
    assert ordem == [ns[0], ns[2]] and f['feitos'] == 2 and f['erros'] == 0


def test_fotos_do_lote_vao_para_a_ia(app, lotes8204):
    import base64
    png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
    from app.http import rotas
    n = app.analise.tabela(8204)[0]['lote']
    with pytest.raises(rotas.Erro): rotas.fotos_enviar(app, {'leilao': '8204', 'lote': str(n)}, b'nao e imagem')
    r = rotas.fotos_enviar(app, {'leilao': '8204', 'lote': str(n)}, png)
    assert len(r['fotos']) == 1 and rotas.foto_ver(app, {'leilao': '8204', 'lote': str(n), 'nome': r['nome']}, b'').tipo == 'image/png'
    assert rotas.foto_ver(app, {'leilao': '8204', 'lote': str(n), 'nome': '../leilao.db'}, b'').status == 404
    vistas = []
    class IAFalsa:
        nome = 'falsa'
        def parecer_profundo(self, dados, fotos=()):
            vistas.extend(fotos); return {'veredito': 'Evitar', 'resumo': 'sem vidro', 'fotos_vistas': [{'foto': '1', 'o_que_vi': 'sem vidro'}]}
    app.parecer_ia.ia = IAFalsa()
    app.parecer_ia.pedir(8204, n)
    for _ in range(50):
        if app.parecer_ia.ler(8204, n)['pedido']['estado'] != 'pensando': break
        time.sleep(0.1)
    assert len(vistas) == 1 and vistas[0].endswith('.png')
    assert app.parecer_ia.ler(8204, n)['salvo']['parecer']['_fotos'] == 1
    assert rotas.foto_apagar(app, {'leilao': '8204', 'lote': str(n), 'nome': r['nome']}, b'')['fotos'] == []


def test_parecer_ia_baixa_as_fotos_do_site_uma_vez(app, lotes8204):
    from app.infra.freitas import links_fotos
    base = 'https://cdn3.freitasleiloeiro.com.br/LEILOES/8211/FOTOS/041/'
    h = f'<img src="{base}LT041_02.JPG"><img src="{base}LT041_01.JPG"><img src="{base}LT041_01.JPG"><img src="{base}LTFOTO_KM.JPG">'
    assert links_fotos(h) == [base + 'LT041_01.JPG', base + 'LT041_02.JPG']
    n = sorted(lotes8204)[0]
    site, _ = app.parecer_ia.leiloeiros.de(8204)
    chamadas = []
    site.fotos_do_lote = lambda lid, lote: chamadas.append(lote) or [b'\xff\xd8\xff123', b'<html>bloqueado']
    assert app.parecer_ia.baixar_fotos(8204, n) == 1
    assert app.parecer_ia.baixar_fotos(8204, n) == 0 and len(chamadas) == 1
