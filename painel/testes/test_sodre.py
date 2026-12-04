"""Sodré Santoro: os dados chegam pela ponte do Chrome (o site bloqueia o Python). Amostra REAL do ping do telão em
testes/sodre/ping.xml (leilão 29314, lote 0139, 01/12/2026), com os dados pessoais trocados por "*"."""
import json, os, threading, time, urllib.request
import pytest

from conftest import D, FichaFalsa, LeitorFalso, VideoFalso
from app.montagem import App
from app.infra import sodre

XML = open(os.path.join(D, 'testes', 'sodre', 'ping.xml'), encoding='utf-8').read()
VIDEO = 'https://embed.red5.net/player.html?host=x&app=live&stream_name=stream-1&mode=sub'


def novo(tmp_path):
    s = sodre.Sodre(str(tmp_path), None)
    return App(banco=str(tmp_path / 's.db'), leiloeiro=FichaFalsa(), sodre=s, video=VideoFalso(), leitor=LeitorFalso(), ia_ligada=False), s

# ---------------- leitura do XML ----------------
def test_xml_real_vira_leitura():
    p = sodre.ler_xml(XML)
    assert len(p['lotes']) == 6 and p['lotes'][0] == {'nu': 3, 'lote_id': '2832369'}
    r = sodre.leitura(p)
    assert (r['lote'], r['lance'], r['fase'], r['titulo'], r['ano']) == (139, 28000, 'DOU-LHE DUAS', 'FORD/TERRITORY TIT', '2021/2022')

def test_dado_pessoal_nunca_passa():
    xml = XML.replace('<usuario></usuario>', '<usuario email="fulano@exemplo.com" nome="Fulano"></usuario>')
    p = sodre.ler_xml(xml)
    assert 'fulano' not in json.dumps(p) and 'exemplo.com' not in json.dumps(p)

def test_ficha_da_sodre_taxa_sem_comissao():
    p = sodre.ler_xml(XML)
    f = sodre.ler_ficha(p['status']['desc_lote'], p['status']['nm_info_taxa'], p['detalhe'])
    assert f['taxa'] == 2350                  # só o depósito fixo; o campo `taxa` do lance (4.678,89) já inclui a comissão: não usar
    assert f['logistica_pct'] == 0.03 and 'logística 3%' in f['defeitos'] and 'Média monta' in f['defeitos']
    assert f['km'] == 56488 and f['patio'] == 'Guarulhos/SP' and '45 dias' in f['documento']

def test_media_monta_e_perfil_de_sinistro():
    from app.dominio import ficha
    assert ficha.perfil('Média monta · air-bags danificados')[1] == 'Desconto – Sinistro recuperado ou blindado'

def test_reconhece_link_do_telao():
    assert sodre.Sodre.reconhece('https://leilao.sodresantoro.com.br/app/telao/?ref=29314') == '29314'
    assert sodre.Sodre.reconhece('https://leilao.sodresantoro.com.br/leilao/29314/lote/2832173/') == '29314'
    assert sodre.Sodre.reconhece('https://www.vipleiloes.com.br/eventoonline/index/301126bssc') is None

def test_status_de_outro_lote_nao_vira_o_lote_no_ar():
    """o ping trouxe o status de um lote, mas o que está no ar é outro: o painel não mistura os dois."""
    xml = XML.replace('lote_aovivo="0139"', 'lote_aovivo="0140"').replace('lote_id_aovivo="2832173"', 'lote_id_aovivo="2832174"')
    r = sodre.leitura(sodre.ler_xml(xml))
    assert r['lote'] == 140 and r['lance'] is None and r['titulo'] == ''

# ---------------- ponte -> banco -> card ----------------
def test_ponte_cria_leilao_lote_e_card(tmp_path):
    a, s = novo(tmp_path)
    r = a.ponte.receber('sodre', '29314', XML, VIDEO)
    lid = r['leilao']
    assert lid >= 900000 and r['lote'] == 139 and a.leiloeiros.nome_de(lid) == 'sodre'
    l = a.repos.lotes.lote(lid, 139)
    assert l['titulo'] == 'FORD/TERRITORY TIT' and l['valor'] == 28000 and l['ref'] == '2832173'
    c = a.tela.site(lid, 'A', s.validade)
    assert (c['estado'], c['lote'], c['lance'], c['fase']) == ('ok', 139, 28000, 'DOU-LHE DUAS') and not c['parado']
    assert a.acompanhar.transmissao[lid] == VIDEO
    an = a.analise.ler(lid, 139)                       # análise inicial (estimativa) criada; a completa só quando clicar
    assert an['perfil_desconto'] == 'Desconto – Sinistro recuperado ou blindado' and an['taxa'] == 2350   # usa a ficha (média monta), nunca "limpo"
    assert 'Média monta' in an['defeitos'] and an['desconto_aplicado'] >= 0.35

def test_ponte_parada_vira_dados_parados(tmp_path):
    a, s = novo(tmp_path)
    lid = a.ponte.receber('sodre', '29314', XML)['leilao']
    a.tela.site(lid, 'A', s.validade)
    c = a.tela.site(lid, 'A', validade=0.0001)        # nada novo da ponte dentro da validade
    time.sleep(0.01)
    c = a.tela.site(lid, 'A', validade=0.0001)
    assert c['estado'] == 'lendo' and c['parado'] and c['ultimo_lote'] == 139

def test_painel_nunca_consulta_a_sodre(tmp_path):
    a, s = novo(tmp_path)
    lid = a.ponte.receber('sodre', '29314', XML)['leilao']
    a.acompanhar.olhando(lid)
    antes = a.repos.leituras.mais_recente(f'site:{lid}')['id']
    a.acompanhar.passo_site()                          # o acompanhamento não lê nada da Sodré: só a ponte manda
    assert a.repos.leituras.mais_recente(f'site:{lid}')['id'] == antes and s.consultas_ultimo_minuto() == 0

def test_analise_por_regras_usa_a_ficha_da_ponte(tmp_path):
    a, s = novo(tmp_path)
    lid = a.ponte.receber('sodre', '29314', XML)['leilao']
    st = {'estado': 'gerando', 'passos': [], 'msg': ''}
    r = a.analisar.analisar(lid, 139, st)
    assert r['taxa'] == 2350 and r['perfil_desconto'] == 'Desconto – Sinistro recuperado ou blindado' and 'Média monta' in r['defeitos']

# ---------------- HTTP: a ponte chama o painel de dentro do Chrome ----------------
@pytest.fixture
def servidor(tmp_path):
    from http.server import ThreadingHTTPServer
    from app.http.servidor import criar_handler
    a, s = novo(tmp_path)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), criar_handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{srv.server_address[1]}', a
    srv.shutdown()

def test_http_ponte_com_cors(servidor):
    base, a = servidor
    origem = 'https://leilao.sodresantoro.com.br'
    pre = urllib.request.urlopen(urllib.request.Request(base + '/api/ponte/sodre', method='OPTIONS', headers={'Origin': origem}), timeout=10)
    assert pre.status == 204 and pre.headers['Access-Control-Allow-Origin'] == origem
    corpo = json.dumps({'leilao': '29314', 'xml': XML, 'video': VIDEO}).encode()
    r = urllib.request.urlopen(urllib.request.Request(base + '/api/ponte/sodre', data=corpo, method='POST',
                                                      headers={'Origin': origem, 'Content-Type': 'application/json'}), timeout=10)
    d = json.loads(r.read())
    assert d['ok'] and d['lote'] == 139 and r.headers['Access-Control-Allow-Origin'] == origem
    outro = urllib.request.urlopen(urllib.request.Request(base + '/api/leiloes', headers={'Origin': 'https://evil.example'}), timeout=10)
    assert outro.headers.get('Access-Control-Allow-Origin') is None          # só o telão da Sodré, só nessa rota
    ruim = json.loads(urllib.request.urlopen(urllib.request.Request(base + '/api/ponte/sodre', data=b'{"leilao":"x","xml":"<a/>"}', method='POST'), timeout=10).read())
    assert 'erro' in ruim


@pytest.mark.parametrize('st,fase', [('1', 'ABERTO'), ('2', 'DOU-LHE UMA'), ('3', 'DOU-LHE DUAS'), ('5', 'VENDIDO'), ('7', 'CONDICIONAL'), ('8', 'REPASSE')])
def test_fase_vem_do_st_lote_nao_do_relogio(st, fase):
    """o telão mostra a fase pelo st_lote; 'ter' ("Homologando") é só o relógio do lote."""
    from app.infra.sodre import FASE_ST_LOTE
    from app.dominio.tela import normaliza_fase
    assert normaliza_fase(FASE_ST_LOTE[st]) == fase

def test_lote_sem_numero_ganha_o_numero_real_pela_ponte(tmp_path):
    """antes do leilão a Sodré mostra "Indef.": o lote entra com nº provisório e troca pelo real quando o telão manda a lista."""
    a, s = novo(tmp_path)
    lid = a.repos.leiloes.id_de('sodre', '29314')
    a.repos.leiloes.salvar(lid, 'Sodré 29314', None, None, 'sodre', '29314')
    a.repos.lotes.salvar_lotes(lid, [dict(lote=1001, titulo='FORD/TERRITORY TIT', ano='2021/2022', ref='2832173', status='ABERTO', valor=0)])
    a.analise.gravar(lid, 1001, {'fipe': 113882, 'nota': 5}, origem='manual')
    r = a.ponte.receber('sodre', '29314', XML.replace('<item nu_lote="0003"', '<item nu_lote="0139" lote_id="2832173"></item>\n  <item nu_lote="0003"', 1))
    assert r['lote'] == 139 and a.repos.lotes.lote(lid, 1001) is None
    assert a.repos.lotes.lote(lid, 139)['ref'] == '2832173' and a.analise.ler(lid, 139)['nota'] == 5      # a análise foi junto
