"""VIP Leilões: a disputa vem do próprio site (JSON ObterDadosTela), a lista em páginas de 12 lotes.
Amostras reais do site em testes/vip/ (evento 301126bssc, 30/11/2026). Sem internet."""
import json, os, time
import pytest

from conftest import D, FichaFalsa, LeitorFalso, VideoFalso
from app.montagem import App
from app.infra import vip

V = os.path.join(D, 'testes', 'vip')
PAGINA = open(os.path.join(V, 'lista_pagina.html'), encoding='utf-8').read()
TELA = json.load(open(os.path.join(V, 'tela.json'), encoding='utf-8'))['data']
ANUNCIO = open(os.path.join(V, 'anuncio.txt'), encoding='utf-8').read()
COD = '301126bssc'


class VipFalso(vip.Vip):
    """a VIP de verdade, mas as respostas do site vêm das amostras (e contamos as consultas)."""
    def __init__(self, tela=None):
        super().__init__(None); self.consultas = 0; self.dados_tela = dict(TELA, **(tela or {}))
    def evento(self, cod): self.consultas += 1; return dict(codigo=cod, nome='VIP 30/11 – Financeiras', data='2026-11-30', total=12)
    def lista(self, cod): self.consultas += 1; return vip.ler_cartoes(PAGINA), None
    def lista_offline(self, cod, offline=False): return self.lista(cod)
    def tela(self, cod): self.consultas += 1; return vip.ler_tela(self.dados_tela)
    def ficha_texto(self, cod, n, ref=None): self.consultas += 1; return ANUNCIO


def novo(tmp_path, **tela):
    v = VipFalso(tela)
    return App(banco=str(tmp_path / 'v.db'), leiloeiro=FichaFalsa(), vip=v, video=VideoFalso(), leitor=LeitorFalso(), ia_ligada=False), v

# ---------------- leitura das páginas ----------------
def test_lista_de_lotes_da_vip():
    c = vip.ler_cartoes(PAGINA)
    assert len(c) == 12 and c[13]['titulo'] == 'VOLVO/XC60 3.0TDYNAMIC' and c[13]['ano'] == '2010/2011'
    assert c[13]['status'] == 'CONDICIONAL' and c[13]['valor'] == 5300 and c[13]['tem_lance'] and c[13]['km'] == 145259
    assert c[13]['ref'] == 'volvo-xc60-30tdynamic-371362'
    assert c[20]['titulo'].startswith('LR/EVOQUE')                    # Land Rover vira LR (a busca da FIPE entende)

def test_tela_do_site_vira_leitura():
    r = vip.ler_tela(TELA)
    assert (r['lote'], r['lance'], r['fase'], r['titulo']) == (105, 35400, 'DOU-LHE DUAS', 'AUDI/A3 SPB 1.8TFSI')
    assert 'streaming' in r['transmissao']
    sem_lance = vip.ler_tela(dict(TELA, ofertaQuantidade=0, ofertaAtual=9500.0))
    assert sem_lance['lance'] is None and sem_lance['inicial'] == 9500          # valor inicial não é lance
    assert 'erro' in vip.ler_tela(dict(TELA, anuncioNumero=None))

def test_ficha_da_vip():
    f = vip.ler_ficha(ANUNCIO)
    assert 'BLINDADO' in f['defeitos'] and f['taxa'] == 1900 and f['patio'].endswith('/RJ')

def test_reconhece_link_da_vip():
    assert vip.Vip.reconhece('https://www.vipleiloes.com.br/eventoonline/index/301126bssc') == '301126bssc'
    assert vip.Vip.reconhece('https://www.vipleiloes.com.br/evento/detalhes/301126BSSC') == '301126bssc'
    assert vip.Vip.reconhece('https://youtu.be/SbFwu4NrExw') is None

# ---------------- assistente -> importar -> card ----------------
def test_link_da_vip_abre_o_leilao_e_importa(tmp_path):
    a, v = novo(tmp_path)
    c = a.abrir.conferir('https://www.vipleiloes.com.br/eventoonline/index/301126bssc')
    assert c['tipo'] == 'leilao' and c['leiloeiro'] == 'vip' and c['ao_vivo'] and c['leilao'] >= 900000 and 'streaming' in c['transmissao']
    r = a.abrir.confirmar(None, None, 'https://www.vipleiloes.com.br/eventoonline/index/301126bssc')
    assert r['fonte'] == 'site' and r['leilao'] == c['leilao']
    for _ in range(300):
        if not a.importar.importando(r['leilao']): break
        time.sleep(0.05)
    ls = {l['lote']: l for l in a.analise.lotes_painel(r['leilao'])}
    assert len(ls) == 12
    assert ls[14]['origem'] == 'planilha' and ls[14]['faixa']['taxa'] == 1900        # HB20S da planilha (V14): mesmo carro
    assert ls[13]['origem'] in ('fipe', 'sem') and ls[13]['ref']                     # Volvo: fora da planilha
    assert a.leiloeiros.nome_de(r['leilao']) == 'vip'
    assert a.abrir.confirmar(None, None, 'https://www.vipleiloes.com.br/eventoonline/index/301126bssc')['leilao'] == r['leilao']   # não duplica

def test_planilha_nao_mistura_lote_de_outro_evento(tmp_path):
    from app.casos.importar_leilao import ImportarLeilao
    faixas = {'V14': {'nome': 'Hyundai HB20S 1.6 Comfort', 'modelo_fipe': 'HB20S Comfort Plus 1.6 Flex 16V Mec. 4p'}}
    assert ImportarLeilao._chave_planilha('vip', 1, 14, {'titulo': 'HYUNDAI/HB20S 1.6M COMF'}, faixas) == 'V14'
    assert ImportarLeilao._chave_planilha('vip', 1, 14, {'titulo': 'FIAT/PALIO FIRE FLEX'}, faixas) is None

def test_card_da_vip_segue_o_site(tmp_path):
    a, v = novo(tmp_path, anuncioNumero='13', ofertaAtual=6000.0, ofertaQuantidade=4, anuncioSituacao='Dou-lhe uma')
    lid = a.abrir.confirmar(None, None, 'https://www.vipleiloes.com.br/eventoonline/index/301126bssc')['leilao']
    a.importar.importar(lid, log=lambda *x: None)
    v.consultas = 0
    a.acompanhar.passo_site()
    assert v.consultas == 0                                            # ninguém olhando: o site não é consultado
    a.acompanhar.olhando(lid)
    a.acompanhar.passo_site()
    c = a.tela.site(lid, 'A')
    assert (c['estado'], c['lote'], c['lance'], c['fase']) == ('ok', 13, 6000, 'DOU-LHE UMA') and v.consultas == 1
    assert a.repos.lotes.lote(lid, 13)['valor'] == 6000                  # lance do site entra no banco
    v.dados_tela.update(anuncioNumero='999')                            # lote que não está na lista: nunca chuta outro
    a.acompanhar.passo_site()
    c = a.tela.site(lid, 'A')
    assert c['estado'] == 'lendo' and c['ultimo_lote'] == 13 and 'não está na lista' in c['motivo']

def test_analise_por_regras_le_a_ficha_da_vip(tmp_path):
    a, v = novo(tmp_path)
    lid = a.abrir.confirmar(None, None, 'https://www.vipleiloes.com.br/eventoonline/index/301126bssc')['leilao']
    a.importar.importar(lid, log=lambda *x: None)
    st = {'estado': 'gerando', 'passos': [], 'msg': ''}
    r = a.analisar.analisar(lid, 13, st)
    assert r['taxa'] == 1900 and 'BLINDADO' in r['defeitos'] and r['perfil_desconto'] == 'Desconto – Sinistro recuperado ou blindado'

def test_painel_da_vip_traz_links_do_site(tmp_path):
    from app.http import rotas
    a, v = novo(tmp_path)
    lid = a.abrir.confirmar(None, None, 'https://www.vipleiloes.com.br/eventoonline/index/301126bssc')['leilao']
    a.importar.importar(lid, log=lambda *x: None)
    a.acompanhar.olhando(lid); a.acompanhar.passo_site()
    d = rotas.painel(a, {'leilao': str(lid), 'site': '1'}, b'')
    l13 = next(l for l in d['lotes'] if l['lote'] == 13)
    assert l13['link'].endswith('/evento/anuncio/volvo-xc60-30tdynamic-371362') and 'streaming' in d['transmissao'] and d['leiloeiro'] == 'vip'
