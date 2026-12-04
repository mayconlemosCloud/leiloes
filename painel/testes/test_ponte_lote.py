"""Refazer da análise profunda: lê a página do lote no site (pela ponte) antes da IA."""
import time
from app.casos.parecer_ia import ParecerIA
from app.infra.fotos import Fotos
from app.infra.sodre import Sodre

JPG = b'\xff\xd8\xff' + b'x' * 100


class Lotes:
    def lote(self, lid, n): return {'lote': n, 'titulo': 'JEEP/RENEGADE', 'ano': '2021/2021', 'status': 'ABERTO', 'ref': '2833346'}

class Site:
    pela_ponte = True
    def link_lote(self, cod, n, ref): return f'https://leilao.sodresantoro.com.br/leilao/{cod}/lote/{ref}/'

class Leiloeiros:
    def de(self, lid): return Site(), '29328'

class IA:
    def parecer_profundo(self, dados, fotos=()): return {'veredito': 'Com cuidado'}


def _parecer():
    p = ParecerIA(None, Lotes(), Leiloeiros(), None, None, ia=IA())
    p._rodar = lambda lid, n, st: st.update(estado='pronto')      # sem IA de verdade
    return p


def test_refazer_espera_a_pagina_do_site_e_so_depois_roda():
    p = _parecer()
    r = p.pedir_do_site(900003, 251, porta=8767)
    assert r['estado'] == 'buscando'
    assert r['abrir'] == 'https://leilao.sodresantoro.com.br/leilao/29328/lote/2833346/#painel=900003-251-8767'
    assert p.situacao(900003)['avulsos'] == [251]                   # aparece no alto da página
    assert p.pedir_do_site(900003, 251)['estado'] == 'buscando'      # clicar de novo não dispara outra
    assert p.pagina_recebida(900003, 251) == {'comecou': True}
    time.sleep(0.1)
    assert p.pedidos[(900003, 251)]['estado'] == 'pronto'
    assert p.pagina_recebida(900003, 251) == {'comecou': False}      # ponte sem pedido não dispara IA


def test_fotos_do_site_sao_trocadas_e_as_coladas_ficam(tmp_path):
    f = Fotos(str(tmp_path))
    minha = f.salvar(1, 2, JPG)
    site = f.salvar(1, 2, JPG, do_site=True)
    assert site.endswith('s.jpg') and set(f.listar(1, 2)) == {minha, site}
    assert f.apagar_do_site(1, 2) == 1
    assert f.listar(1, 2) == [minha]


def test_pagina_do_lote_entra_na_ficha(tmp_path):
    s = Sodre(pasta_fontes=str(tmp_path))
    s.salvar_pagina('29328', 328, 'Combustível: Híbrido\nKM: Indefinido')
    t = s.ficha_texto('29328', 328)
    assert 'Página do lote no site da Sodré' in t and 'Combustível: Híbrido' in t
