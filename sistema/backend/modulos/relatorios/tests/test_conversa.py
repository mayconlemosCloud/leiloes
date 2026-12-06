"""Conversa sobre a análise (protótipo design/prototipo-perguntar-analise.html): perguntar sobre cada bloco."""

import pytest

from modulos.relatorios.models import Pergunta


@pytest.fixture
def com_relatorio(client, django_capture_on_commit_callbacks, lote, nova_pessoa):
    """ana com o relatório pronto do lote (a IA de teste responde na hora)."""
    ana = nova_pessoa('ana', relatorios=1)
    client.force_login(ana)
    with django_capture_on_commit_callbacks(execute=True):
        client.post(f'/api/relatorios/{lote.id}/pedir')
    return ana


def perguntar(client, cb, lote, bloco, texto):
    with cb(execute=True):
        return client.post(
            f'/api/relatorios/{lote.id}/conversa', {'bloco': bloco, 'texto': texto}, 'application/json'
        )


def test_pergunta_sobre_o_bloco_e_responde_com_a_conta_do_sistema(
    client, django_capture_on_commit_callbacks, lote, com_relatorio
):
    r = perguntar(client, django_capture_on_commit_callbacks, lote, 'mercado', 'Por quanto você revende?')
    assert r.status_code == 200, r.content
    assert r.json()['estado'] == 'na_fila'

    conversa = client.get(f'/api/relatorios/{lote.id}/conversa').json()
    assert len(conversa) == 1
    p = conversa[0]
    assert p['estado'] == 'pronta' and p['bloco'] == 'mercado' and p['ia'] == 'IA de teste'
    # a IA recebe o nome do bloco e o "vende por" do sistema (não inventa outro valor)
    assert p['resposta'].startswith('Sobre Mercado de revenda: vendendo normal, ')
    assert p['base'] == 'conta do sistema' and p['corrigir'] is False

    # a segunda pergunta leva a conversa anterior
    perguntar(client, django_capture_on_commit_callbacks, lote, 'pecas', 'Esse preço está errado?')
    segunda = client.get(f'/api/relatorios/{lote.id}/conversa').json()[1]
    assert segunda['resposta'].endswith('Perguntas antes: 1.')
    assert segunda['corrigir'] is True


def test_so_quem_tem_o_relatorio_pergunta(client, django_capture_on_commit_callbacks, lote, nova_pessoa):
    client.force_login(nova_pessoa('bia'))
    r = perguntar(client, django_capture_on_commit_callbacks, lote, 'mercado', 'oi')
    assert r.status_code == 404
    assert r.json()['codigo'] == 'relatorio_indisponivel'


def test_bloco_desconhecido_e_pergunta_vazia(client, django_capture_on_commit_callbacks, lote, com_relatorio):
    assert perguntar(client, django_capture_on_commit_callbacks, lote, 'xyz', 'oi').json()['codigo'] == (
        'bloco_desconhecido'
    )
    assert perguntar(client, django_capture_on_commit_callbacks, lote, 'mercado', '  ').json()['codigo'] == (
        'pergunta_vazia'
    )


def test_uma_pergunta_por_vez(client, lote, com_relatorio):
    # sem executar a fila: a primeira fica esperando
    client.post(f'/api/relatorios/{lote.id}/conversa', {'bloco': 'mercado', 'texto': 'a'}, 'application/json')
    r = client.post(
        f'/api/relatorios/{lote.id}/conversa', {'bloco': 'mercado', 'texto': 'b'}, 'application/json'
    )
    assert r.status_code == 409
    assert Pergunta.objects.count() == 1


def test_ia_que_quebra_marca_a_pergunta_como_falhou(
    client, django_capture_on_commit_callbacks, lote, com_relatorio, settings
):
    settings.IA_CONVERSA = 'modulos.relatorios.tests.test_conversa.ConversaQueQuebra'
    perguntar(client, django_capture_on_commit_callbacks, lote, 'parecer', 'por quê?')
    p = Pergunta.objects.get()
    assert p.estado == 'falhou'
    assert 'acabou o limite' in p.agora


class ConversaQueQuebra:
    def responder(self, pergunta):
        raise RuntimeError('acabou o limite do ChatGPT Plus por agora')
        yield  # pragma: no cover
