from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings

from apps.leiloes.models import Leiloeiro
from apps.moldes.models import Molde, validar_regioes


class MoldeFreitasTest(TestCase):
    def test_molde_da_freitas_ja_vem_no_banco(self):
        r = self.client.get('/api/moldes/freitas/').json()
        self.assertEqual(r['versao'], 1)
        self.assertEqual(set(r['regioes']), {'topo', 'fase', 'caixa', 'titulo'})
        # mesma região do painel: topo (40, 58, 770, 95) em 854x480
        self.assertEqual(r['regioes']['topo'], [0.0468, 0.1208, 0.9016, 0.1979])

    def test_leiloeiro_sem_molde_da_404(self):
        Leiloeiro.objects.create(slug='vip', nome='VIP')
        self.assertEqual(self.client.get('/api/moldes/vip/').status_code, 404)

    def test_so_um_molde_ativo_por_leiloeiro(self):
        freitas = Leiloeiro.objects.get(slug='freitas')
        with self.assertRaises(IntegrityError):
            Molde.objects.create(leiloeiro=freitas, versao=2, regioes={'topo': [0, 0, 1, 1]})


class ValidarRegioesTest(TestCase):
    def test_aceita_fracoes(self):
        validar_regioes({'topo': [0.1, 0.1, 0.9, 0.2]})

    def test_recusa(self):
        for errado in ({}, {'topo': [0, 0, 1]}, {'topo': [0.5, 0, 0.4, 1]}, {'topo': [0, 0, 2, 1]}, {'outra': [0, 0, 1, 1]}):
            with self.assertRaises(ValidationError, msg=errado):
                validar_regioes(errado)


class PaginaDeTesteTest(TestCase):
    @override_settings(DEBUG=False)
    def test_some_fora_do_pc(self):
        self.assertEqual(self.client.get('/teste/ocr/').status_code, 404)
        self.assertEqual(self.client.get('/teste/quadros/t10.png').status_code, 404)

    @override_settings(DEBUG=True)
    def test_no_pc_abre(self):
        self.assertContains(self.client.get('/teste/ocr/'), 'Teste do OCR no navegador')

    @override_settings(DEBUG=True)
    def test_quadro_fora_da_lista_nao_abre(self):
        self.assertEqual(self.client.get('/teste/quadros/qualquer.png').status_code, 404)
