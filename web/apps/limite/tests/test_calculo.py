from decimal import Decimal as D

from django.test import SimpleTestCase

from apps.limite.calculo import avaliar, faixa, limite, total_pago


class LimiteTest(SimpleTestCase):
    def test_limite_so_fipe_e_taxa(self):
        # (72.300 − 1.500) ÷ 1,05 = 67.428,57
        self.assertEqual(limite(72300, 1500), D('67428.57'))

    def test_no_limite_o_total_pago_bate_na_fipe(self):
        teto = limite(72300, 1500)
        self.assertAlmostEqual(float(total_pago(teto, 1500)), 72300, delta=0.01)

    def test_sem_fipe_nao_ha_limite(self):
        self.assertIsNone(limite(None, 1500))
        self.assertIsNone(limite(0))

    def test_taxa_maior_que_fipe_da_zero(self):
        self.assertEqual(limite(1000, 5000), D('0.00'))

    def test_total_pago_lance_mais_5_mais_taxa(self):
        self.assertEqual(total_pago(48000, 1500), D('51900.00'))


class FaixaTest(SimpleTestCase):
    def test_faixas(self):
        self.assertEqual(faixa(70, 100), 'otimo')
        self.assertEqual(faixa(70.01, 100), 'bom')
        self.assertEqual(faixa(85, 100), 'bom')
        self.assertEqual(faixa(100, 100), 'apertado')
        self.assertEqual(faixa(100.01, 100), 'passou')

    def test_sem_lance_ou_limite(self):
        self.assertIsNone(faixa(None, 100))
        self.assertIsNone(faixa(50, None))


class AvaliarTest(SimpleTestCase):
    def test_card_completo(self):
        r = avaliar(72300, 1500, lance=48000)
        self.assertEqual(r['limite'], D('67428.57'))
        self.assertEqual(r['limite_pessoal'], r['limite'])
        self.assertEqual(r['faixa'], 'bom')
        self.assertEqual(r['total_pago'], D('51900.00'))

    def test_margem_pessoal_aperta_a_faixa(self):
        r = avaliar(72300, 1500, lance=48000, margem=0.8)
        self.assertEqual(r['limite_pessoal'], D('53942.86'))
        self.assertEqual(r['faixa'], 'apertado')

    def test_margem_invalida(self):
        with self.assertRaises(ValueError):
            avaliar(72300, 1500, margem=1.2)

    def test_sinistro_nao_muda_o_limite(self):
        # não existe parâmetro de sinistro: o limite é o mesmo para qualquer lote com a mesma FIPE e taxa
        self.assertEqual(avaliar(50000, 0)['limite'], limite(50000, 0))
