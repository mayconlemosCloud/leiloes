import pytest
from django.contrib.auth import get_user_model
from hypothesis import given
from hypothesis import settings as hsettings
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase

from modulos.creditos import api as creditos
from nucleo.erros import ErroDeNegocio


def test_sem_saldo_nao_reserva(nova_pessoa):
    ana = nova_pessoa()
    with pytest.raises(ErroDeNegocio) as erro:
        creditos.reservar(pessoa=ana, motivo='relatorio-1')
    assert erro.value.codigo == 'sem_saldo'
    assert erro.value.status == 402


def test_aviso_repetido_do_pix_nao_soma_duas_vezes(nova_pessoa):
    ana = nova_pessoa()
    creditos.comprar(pessoa=ana, quantidade=5, referencia='pix-abc')
    creditos.comprar(pessoa=ana, quantidade=5, referencia='pix-abc')
    assert creditos.saldo(ana.pk) == 5


def test_reservar_duas_vezes_o_mesmo_pedido_gasta_uma(nova_pessoa):
    ana = nova_pessoa(relatorios=2)
    creditos.reservar(pessoa=ana, motivo='relatorio-1')
    creditos.reservar(pessoa=ana, motivo='relatorio-1')
    assert creditos.saldo(ana.pk) == 1


def test_usado_nao_volta_e_devolvido_nao_se_usa(nova_pessoa):
    ana = nova_pessoa(relatorios=2)
    creditos.reservar(pessoa=ana, motivo='a')
    creditos.usar(pessoa=ana, motivo='a')
    with pytest.raises(ErroDeNegocio):
        creditos.devolver(pessoa=ana, motivo='a')
    creditos.reservar(pessoa=ana, motivo='b')
    creditos.devolver(pessoa=ana, motivo='b')
    with pytest.raises(ErroDeNegocio):
        creditos.usar(pessoa=ana, motivo='b')
    assert creditos.saldo(ana.pk) == 1


OPERACOES = st.lists(
    st.tuples(st.sampled_from(['comprar', 'reservar', 'usar', 'devolver']), st.integers(0, 3)), max_size=30
)


class LivroRazaoTests(TestCase):
    """Sequências aleatórias de compra, reserva, uso e devolução. Em todas: o saldo nunca fica
    negativo e sempre bate com um modelo simples feito à parte."""

    @given(operacoes=OPERACOES)
    @hsettings(max_examples=80, deadline=None)
    def test_saldo_bate_com_o_modelo(self, operacoes):
        pessoa = get_user_model().objects.create_user(username='modelo')
        compradas: set[str] = set()
        compras = 0
        pedidos: dict[str, str] = {}  # motivo -> reservado | usado | devolvido

        for operacao, n in operacoes:
            motivo = f'pedido-{n}'
            ativos = sum(1 for e in pedidos.values() if e in ('reservado', 'usado'))
            saldo_modelo = compras - ativos
            try:
                if operacao == 'comprar':
                    creditos.comprar(pessoa=pessoa, quantidade=n + 1, referencia=f'pix-{n}')
                    if f'pix-{n}' not in compradas:
                        compradas.add(f'pix-{n}')
                        compras += n + 1
                elif operacao == 'reservar':
                    creditos.reservar(pessoa=pessoa, motivo=motivo)
                    if motivo not in pedidos:
                        assert saldo_modelo >= 1
                        pedidos[motivo] = 'reservado'
                elif operacao == 'usar':
                    creditos.usar(pessoa=pessoa, motivo=motivo)
                    assert pedidos.get(motivo) in ('reservado', 'usado')
                    pedidos[motivo] = 'usado'
                else:
                    creditos.devolver(pessoa=pessoa, motivo=motivo)
                    assert pedidos.get(motivo) in ('reservado', 'devolvido')
                    pedidos[motivo] = 'devolvido'
            except ErroDeNegocio as erro:
                if erro.codigo == 'sem_saldo':
                    assert motivo not in pedidos and saldo_modelo < 1
                elif erro.codigo == 'sem_reserva':
                    assert pedidos.get(motivo) not in ('reservado', 'usado')
                else:
                    assert pedidos.get(motivo) not in ('reservado', 'devolvido')

            ativos = sum(1 for e in pedidos.values() if e in ('reservado', 'usado'))
            saldo = creditos.saldo(pessoa.pk)
            assert saldo >= 0
            assert saldo == compras - ativos
