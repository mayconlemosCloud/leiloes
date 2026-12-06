import json

from integracoes import ia_openai


def test_modelos_do_codex_vem_da_conta(tmp_path, monkeypatch):
    (tmp_path / 'models_cache.json').write_text(
        json.dumps(
            {
                'models': [
                    {
                        'slug': 'a',
                        'display_name': 'A',
                        'visibility': 'list',
                        'input_modalities': ['text', 'image'],
                    },
                    {'slug': 'b', 'display_name': 'B', 'visibility': 'hide', 'input_modalities': ['image']},
                    {'slug': 'c', 'display_name': 'C', 'visibility': 'list', 'input_modalities': ['text']},
                ]
            }
        ),
        encoding='utf-8',
    )
    (tmp_path / 'config.toml').write_text('model = "a"\n', encoding='utf-8')
    monkeypatch.setattr(ia_openai, 'PASTA_CODEX', tmp_path)
    m = ia_openai.Codex.modelos()
    assert [x['id'] for x in m] == ['a']  # escondido e sem foto ficam de fora
    assert m[0]['padrao'] is True
    assert ia_openai.Codex().modelo == 'a'


def test_passos_de_pesquisa_em_portugues():
    assert (
        ia_openai._passo_busca({'type': 'search', 'query': 'mt-09 recall'})
        == 'Pesquisando na internet: mt-09 recall'
    )
    assert (
        ia_openai._passo_busca({'type': 'open_page', 'url': 'https://www.olx.com.br/x'})
        == 'Lendo www.olx.com.br'
    )
    assert (
        ia_openai._passo_busca({'type': 'find_in_page', 'pattern': 'D__-___1'})
        == 'Conferindo um trecho da página'
    )
    assert ia_openai._em_portugues('Our most capable model for complex coding.').startswith('o mais forte')
    assert (
        ia_openai._em_portugues('Legacy fast model for simpler tasks.')
        == 'antigo · rápido e econômico, para coisas simples'
    )


def test_limite_do_chatgpt_diz_quando_libera(monkeypatch):
    """06/12: o Codex respondeu 'usage limit ... try again at 2:02 PM'; a tela precisa dizer o horário em português."""
    import io

    import pytest

    from integracoes import ia_openai

    saida = (
        '{"type":"turn.started"}\n'
        '{"type":"error","message":"You\'ve hit your usage limit. Upgrade to Pro or try again at 2:02 PM."}\n'
    )

    class Proc:
        stdin = io.StringIO()
        stdout = io.StringIO(saida)
        stderr = io.StringIO('')

        def wait(self, timeout=None):
            return 1

        def poll(self):
            return 1

    monkeypatch.setattr(ia_openai.subprocess, 'Popen', lambda *a, **k: Proc())
    with pytest.raises(RuntimeError, match='libera às 14:02'):
        list(ia_openai._rodar_codex('codex', 'gpt-x', 'oi', []))
