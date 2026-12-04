import sqlite3
import tempfile
from decimal import Decimal as D
from pathlib import Path

from django.test import TestCase, override_settings

from apps.leiloes.importar_painel import avisos, importar
from apps.leiloes.models import Leilao, Lote


def banco_do_painel(pasta):
    """banco no formato do painel antigo, só com o que a importação lê."""
    arq = Path(pasta) / 'leilao.db'
    c = sqlite3.connect(arq)
    c.executescript('''
      create table leiloes (id integer primary key, nome text, data text, video text, atualizado real, leiloeiro text, codigo text);
      create table lotes (leilao integer, lote integer, titulo text, ano text, status text, valor real, tem_lance integer,
                          lance_ts real, atualizado real, ref text);
      create table lances (leilao integer, lote integer, ts real, valor real, fonte text);
      insert into lances values (8204, 40, 2, 40000, 'site');
      insert into lances values (8204, 40, 1, 39000, 'site');
      create table analise_lote (leilao integer, lote integer, fipe real, modelo_fipe text, taxa real, documento text, defeitos text, gravidade text);
      insert into leiloes values (8204, 'Freitas 30/11 — Bradesco', '2026-11-30', 'x', 0, null, null);
      insert into lotes values (8204, 40, 'VW/VIRTUS CL AD', '2018/2019', '', 0, 0, null, 0, null);
      insert into lotes values (8204, 41, 'VW/GOL', '2015', '', 15000, 0, null, 0, null);
      insert into analise_lote values (8204, 40, 73842, 'VIRTUS Comfort. 200 TSI', 2350, '40 dias úteis', 'SEM ESTEPE', null);
    ''')
    c.commit()
    c.close()
    return arq


class ImportarDoPainelTest(TestCase):
    def test_traz_leilao_lotes_fipe_taxa_e_avisos(self):
        with tempfile.TemporaryDirectory() as d:
            leilao, n = importar(banco_do_painel(d), 8204)
            self.assertEqual(n, 2)
            importar(Path(d) / 'leilao.db', 8204)            # de novo: atualiza, não duplica
        self.assertEqual(Leilao.objects.count(), 1)
        self.assertEqual((leilao.leiloeiro.slug, leilao.codigo), ('freitas', '8204'))
        virtus = Lote.objects.get(numero=40)
        self.assertEqual((virtus.ano_fabricacao, virtus.ano_modelo, virtus.taxa, virtus.fipe_informada), (2018, 2019, D('2350'), D('73842')))
        self.assertEqual(virtus.avisos, ['Documento: 40 dias úteis', 'SEM ESTEPE'])
        gol = Lote.objects.get(numero=41)
        self.assertEqual((gol.ano_modelo, gol.fipe_informada, gol.avisos), (2015, None, []))
        # lance inicial: 1º do histórico; sem histórico e sem lance, o valor do lote
        self.assertEqual((virtus.lance_inicial, gol.lance_inicial), (D('39000'), D('15000')))
        self.assertIn('leilaoId=8204&loteNumero=40', virtus.link)

    def test_leilao_que_nao_existe(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            importar(banco_do_painel(d), 1)

    def test_normal_nao_vira_aviso(self):
        self.assertEqual(avisos('Normal', 'Nada declarado além do padrão', None), [])


class ApiTest(TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as d:
            importar(banco_do_painel(d), 8204)

    def test_lista_de_leiloes(self):
        r = self.client.get('/api/leiloes/').json()
        self.assertEqual(r['leiloes'][0]['codigo'], '8204')

    def test_catalogo_com_limite_em_numero(self):
        r = self.client.get('/api/leiloes/freitas/8204/').json()
        virtus = next(x for x in r['lotes'] if x['numero'] == 40)
        self.assertEqual(virtus['fipe'], 73842.0)
        self.assertEqual(virtus['limite'], 68087.62)              # (73842 − 2350) ÷ 1,05
        self.assertEqual(r['leilao']['leiloeiro'], 'freitas')

    def test_catalogo_inexistente(self):
        self.assertEqual(self.client.get('/api/leiloes/freitas/1/').status_code, 404)

    def test_tela_ao_vivo_abre(self):
        self.assertContains(self.client.get('/ao-vivo/'), 'Ler a live')

    @override_settings(DEBUG=False)
    def test_video_de_teste_some_fora_do_pc(self):
        self.assertEqual(self.client.get('/teste/video.mp4').status_code, 404)
