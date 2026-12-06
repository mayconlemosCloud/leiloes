"""O pedido e a leitura da resposta da conversa sobre a análise (iguais para Claude, Codex e OpenAI)."""

import pytest

from integracoes.ia_claude import pedido_conversa, resposta_do_texto
from integracoes.youtube_quadros import links_do_youtube, segundo_do_link, trecho
from modulos.relatorios.portas import PerguntaParaIA

BASE = dict(
    veiculo='Lote 138: moto', bloco='Parecer sobre o lote', parecer={'resumo': 'x', '_fotos': 3}, sistema={}
)


def test_conversa_e_uma_ia_normal_com_internet_fotos_e_links():
    pedido = pedido_conversa(
        PerguntaParaIA(texto='investigue melhor', links=('https://lote', 'https://edital'), **BASE),
        'foto 1: C:/f/1.jpg',
    )
    assert 'você TEM internet' in pedido
    assert 'Não responda "não sei" sem antes tentar' in pedido
    assert 'LINKS DO LOTE: https://lote · https://edital' in pedido
    assert 'IMAGENS JUNTO DESTA MENSAGEM (na ordem):\nfoto 1: C:/f/1.jpg' in pedido
    assert '_fotos' not in pedido
    sem_fotos = pedido_conversa(PerguntaParaIA(texto='oi', **BASE))
    assert 'Este lote não tem fotos.' in sem_fotos


def test_link_do_youtube_e_o_segundo_do_trecho():
    texto = 'olha o video https://www.youtube.com/watch?v=xvg6ovsAjNU&t=14s por favor'
    assert links_do_youtube(texto) == ['https://www.youtube.com/watch?v=xvg6ovsAjNU&t=14s']
    assert segundo_do_link('https://www.youtube.com/watch?v=x&t=14s') == 14
    assert segundo_do_link('https://youtu.be/x?t=1m20s') == 80
    assert segundo_do_link('https://www.youtube.com/watch?v=x&start=90') == 90
    assert segundo_do_link('https://www.youtube.com/watch?v=x') == 0


def test_resposta_da_ia_em_json_ou_texto_solto():
    r = resposta_do_texto(
        'ok {"resposta":"Vende por 28 mil.","base":"conta do sistema","corrigir":true}', 'x'
    )
    assert (r.texto, r.base, r.corrigir) == ('Vende por 28 mil.', 'conta do sistema', True)
    solto = resposta_do_texto('Não sei, confira na visita.', 'x')
    assert solto.texto == 'Não sei, confira na visita.' and solto.base == ''
    with pytest.raises(RuntimeError):
        resposta_do_texto('', 'a IA')


def test_trecho_do_video_cobre_o_que_importa():
    assert trecho(14, 14) == (0.0, 1.23)  # vídeo de 14 s: o vídeo todo, não só o último quadro
    assert trecho(30, 600) == (30, 5)  # 1 minuto a partir do link
    assert trecho(590, 600) == (540, 5)  # link perto do fim: volta o trecho
    assert trecho(20, 0) == (20, 5)  # sem duração (live)
