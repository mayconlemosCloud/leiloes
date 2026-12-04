from decimal import Decimal as D

from django.test import TestCase

from apps.fipe.models import PrecoFipe
from apps.leiloes.models import Leilao, Leiloeiro, Lote
from apps.leiloes.selectors import card, catalogo


class CatalogoTest(TestCase):
    def setUp(self):
        freitas, _ = Leiloeiro.objects.get_or_create(slug='freitas', defaults={'nome': 'Freitas'})
        self.leilao = Leilao.objects.create(leiloeiro=freitas, codigo='8211', nome='Bancos 04/12')
        fipe = PrecoFipe.objects.create(tabela=340, codigo_marca=21, codigo_modelo=6000, ano_modelo=2018, codigo_combustivel=1,
                                        codigo_fipe='001462-1', marca='Fiat', modelo='TORO Freedom 2.4', combustivel='Gasolina',
                                        valor=D('72300'), mes_referencia='dezembro de 2026')
        self.toro = Lote.objects.create(leilao=self.leilao, numero=41, titulo='FIAT/TORO FREEDOM AT', ano_fabricacao=2017,
                                        ano_modelo=2018, taxa=D('1500'), fipe=fipe, avisos=['sinistro de pequena monta'])
        Lote.objects.create(leilao=self.leilao, numero=7, titulo='VW/GOL 1.0', taxa=D('900'))

    def test_catalogo_em_ordem_com_limite(self):
        lotes = catalogo(self.leilao)
        self.assertEqual([x['numero'] for x in lotes], [7, 41])
        self.assertIsNone(lotes[0]['limite'])           # sem FIPE: sem limite, sem chute
        self.assertEqual(lotes[1]['limite'], D('67428.57'))

    def test_aviso_aparece_mas_nao_muda_o_limite(self):
        c = card(self.toro)
        self.assertEqual(c['avisos'], ['sinistro de pequena monta'])
        self.assertEqual(c['limite'], D('67428.57'))

    def test_card_com_lance_e_margem(self):
        c = card(self.toro, lance=48000, margem=0.8)
        self.assertEqual(c['faixa'], 'apertado')
        self.assertEqual(c['total_pago'], D('51900.00'))
        self.assertEqual(c['ano'], '2017/2018')
