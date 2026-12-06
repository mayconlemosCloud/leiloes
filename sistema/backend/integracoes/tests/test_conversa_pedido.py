"""O pedido e a leitura da resposta da conversa sobre a análise (iguais para Claude, Codex e OpenAI)."""

import pytest

from integracoes.ia_claude import pedido_conversa, resposta_do_texto
from modulos.relatorios.portas import PerguntaParaIA


def test_pedido_da_conversa_so_pesquisa_quando_pedem():
    base = dict(
        veiculo='Lote 97: C3 2015',
        bloco='Mercado de revenda',
        parecer={'resumo': 'x', '_fotos': 3},
        sistema={},
    )
    sem = pedido_conversa(PerguntaParaIA(texto='por quê?', **base))
    assert 'NÃO pesquise na internet' in sem and '_fotos' not in sem
    com = pedido_conversa(PerguntaParaIA(texto='pesquisa de novo', pesquisar=True, **base))
    assert 'pesquise na internet e traga o link' in com


def test_resposta_da_ia_em_json_ou_texto_solto():
    r = resposta_do_texto(
        'ok {"resposta":"Vende por 28 mil.","base":"conta do sistema","corrigir":true}', 'x'
    )
    assert (r.texto, r.base, r.corrigir) == ('Vende por 28 mil.', 'conta do sistema', True)
    solto = resposta_do_texto('Não sei, confira na visita.', 'x')
    assert solto.texto == 'Não sei, confira na visita.' and solto.base == ''
    with pytest.raises(RuntimeError):
        resposta_do_texto('', 'a IA')
