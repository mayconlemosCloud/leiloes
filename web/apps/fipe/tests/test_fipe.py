from decimal import Decimal as D

from django.test import SimpleTestCase, TestCase

from apps.fipe import cliente, services
from apps.fipe.models import PrecoFipe

RESPOSTA = {'Valor': 'R$ 72.300,00', 'Marca': 'Fiat', 'Modelo': 'TORO Freedom 2.4 16V Flex Aut.', 'AnoModelo': 2018,
            'Combustivel': 'Gasolina', 'CodigoFipe': '001462-1', 'MesReferencia': 'dezembro de 2026 '}


def consultar_falso(*a):
    return cliente.consultar(*a, post=lambda *_: RESPOSTA)


class ClienteTest(SimpleTestCase):
    def test_valor_em_reais(self):
        self.assertEqual(cliente.valor_em_reais('R$ 72.300,00'), D('72300.00'))

    def test_tabela_atual_pega_a_mais_nova(self):
        tabelas = [{'Codigo': 339, 'Mes': 'novembro/2026 '}, {'Codigo': 340, 'Mes': 'dezembro/2026 '}]
        self.assertEqual(cliente.tabela_atual(post=lambda *a: tabelas), (340, 'dezembro/2026'))

    def test_consultar_monta_o_preco(self):
        d = consultar_falso(340, 21, 6000, 2018, 1)
        self.assertEqual(d['valor'], D('72300.00'))
        self.assertEqual(d['mes_referencia'], 'dezembro de 2026')

    def test_consultar_sem_valor_e_erro(self):
        with self.assertRaises(cliente.ErroFipe):
            cliente.consultar(340, 21, 6000, 2018, 1, post=lambda *a: {'erro': 'x'})


class PrecoComCacheTest(TestCase):
    def test_consulta_uma_vez_por_mes(self):
        chamadas = []

        def contando(*a):
            chamadas.append(a)
            return consultar_falso(*a)

        p1 = services.preco(340, 21, 6000, 2018, 1, consultar=contando)
        p2 = services.preco(340, 21, 6000, 2018, 1, consultar=contando)
        self.assertEqual(p1.pk, p2.pk)
        self.assertEqual(len(chamadas), 1)
        self.assertEqual(p1.valor, D('72300.00'))

    def test_mes_novo_consulta_de_novo_e_guarda_o_antigo(self):
        services.preco(339, 21, 6000, 2018, 1, consultar=consultar_falso)
        services.preco(340, 21, 6000, 2018, 1, consultar=consultar_falso)
        self.assertEqual(PrecoFipe.objects.count(), 2)
