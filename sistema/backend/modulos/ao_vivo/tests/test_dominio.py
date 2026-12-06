import pytest

from modulos.ao_vivo.dominio import lote_confirmado


@pytest.mark.parametrize(
    ('atual', 'recentes', 'esperado'),
    [
        (None, [28, 28], 28),  # duas leituras iguais: confirma
        (None, [28], None),  # uma só: espera
        (28, [28, 29], 28),  # uma leitura diferente não troca
        (28, [29, 29], 29),  # duas iguais trocam
        (28, [None, None], 28),  # OCR não leu: mantém o que estava
        (28, [29, 28, 30, 30], 30),  # só as últimas contam
    ],
)
def test_lote_so_troca_com_leituras_iguais(atual, recentes, esperado):
    assert lote_confirmado(atual, recentes) == esperado
