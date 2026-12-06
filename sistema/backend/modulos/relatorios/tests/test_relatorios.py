from collections.abc import Iterator
from decimal import Decimal

import pytest

from modulos.creditos import api as creditos
from modulos.relatorios.models import Acesso, Relatorio
from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, Resultado


class AnalistaQueQuebra:
    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        yield Andamento(passo=1, total=15, agora='Olhando a foto 1 de 15')
        raise TimeoutError('a IA não respondeu')


class AnalistaContado:
    chamadas = 0

    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        AnalistaContado.chamadas += 1
        yield Andamento(passo=1, total=1, agora='Olhando a foto 1 de 1')
        yield Resultado((Achado('bom', 'ok', ''),), Decimal(16000), Decimal(18500), 3, 'teste')


@pytest.fixture
def pedir(client, django_capture_on_commit_callbacks):
    """Pede como a tela pede: logado, POST na API. A fila roda na hora (ImmediateBackend)."""

    def _pedir(pessoa, lote):
        client.force_login(pessoa)
        with django_capture_on_commit_callbacks(execute=True):
            return client.post(f'/api/relatorios/{lote.id}/pedir')

    return _pedir


def test_sem_saldo_nao_cria_nada(pedir, lote, nova_pessoa):
    resposta = pedir(nova_pessoa(), lote)
    assert resposta.status_code == 402
    assert resposta.json()['codigo'] == 'sem_saldo'
    assert not Relatorio.objects.exists()


def test_pedido_gera_cobra_e_avisa_cada_passo(pedir, client, lote, nova_pessoa, mensagens):
    ana = nova_pessoa('ana', relatorios=2)
    resposta = pedir(ana, lote)

    assert resposta.status_code == 200
    assert resposta.json()['meu'] is True
    relatorio = Relatorio.objects.get(lote=lote)
    assert relatorio.estado == 'pronto'
    assert creditos.saldo(ana.pk) == 1

    avisos = [dado for canal, dado in mensagens if canal == f'pessoal:#{ana.pk}']
    assert avisos[0]['estado'] == 'na_fila'
    # começando + ficha lida (chamando a IA) + 15 fotos
    assert [a['passo'] for a in avisos if a['estado'] == 'gerando'] == [0, *range(16)]
    assert avisos[-1]['estado'] == 'pronto'
    # a tela mostra quem fez e cada etapa feita, em ordem (protótipo v6)
    assert avisos[-1]['ia'] == 'IA de teste'
    etapas = avisos[-1]['etapas']
    assert etapas[0] == 'Conferindo as fotos do lote e a ficha'
    assert etapas[1].startswith('Ficha lida e ') and etapas[1].endswith('Chamando IA de teste')
    assert etapas[2:] == [f'Olhando a foto {n} de 15' for n in range(1, 16)]
    assert avisos[0]['pedido_em'] and avisos[-1]['comecou_em']
    versoes = [a['versao'] for a in avisos]
    assert versoes == sorted(versoes)  # a tela nunca recebe um estado mais velho depois de um mais novo

    completo = client.get(f'/api/relatorios/{lote.id}').json()
    assert completo['margem']['venda_rapida'] == 16000  # IA falsa: 80% de 20.000 (lote sem FIPE)
    assert completo['margem']['corte_rapido'] == 14428.57


def test_clique_duplo_nao_cobra_duas_vezes(pedir, lote, nova_pessoa):
    ana = nova_pessoa('ana', relatorios=2)
    pedir(ana, lote)
    pedir(ana, lote)
    assert creditos.saldo(ana.pk) == 1
    assert Relatorio.objects.count() == 1
    assert Acesso.objects.count() == 1


def test_segunda_pessoa_recebe_na_hora_sem_rodar_a_ia_de_novo(pedir, lote, nova_pessoa, settings):
    settings.IA_ANALISTA = 'modulos.relatorios.tests.test_relatorios.AnalistaContado'
    AnalistaContado.chamadas = 0
    ana, bia = nova_pessoa('ana', relatorios=1), nova_pessoa('bia', relatorios=1)

    pedir(ana, lote)
    resposta = pedir(bia, lote).json()

    assert resposta['estado'] == 'pronto'
    assert AnalistaContado.chamadas == 1
    assert creditos.saldo(bia.pk) == 0


def test_falha_devolve_o_credito_e_da_para_tentar_de_novo(pedir, lote, nova_pessoa, settings):
    ana = nova_pessoa('ana', relatorios=1)
    settings.IA_ANALISTA = 'modulos.relatorios.tests.test_relatorios.AnalistaQueQuebra'
    pedir(ana, lote)
    assert Relatorio.objects.get(lote=lote).estado == 'falhou'
    assert creditos.saldo(ana.pk) == 1  # voltou

    settings.IA_ANALISTA = 'integracoes.tests.analista_de_teste.AnalistaDeTeste'
    pedir(ana, lote)
    relatorio = Relatorio.objects.get(lote=lote)
    assert (relatorio.estado, relatorio.tentativa) == ('pronto', 2)
    assert creditos.saldo(ana.pk) == 0


def test_quem_nao_pediu_nao_ve_o_interesse_dos_outros(pedir, client, lote, nova_pessoa):
    ana, bia = nova_pessoa('ana', relatorios=1), nova_pessoa('bia')
    pedir(ana, lote)
    client.force_login(bia)
    status = client.get('/api/relatorios/status', {'lotes': [lote.id]}).json()
    assert status == [
        {
            'lote_id': lote.id,
            'estado': 'sem_relatorio',
            'passo': 0,
            'total': 0,
            'agora': '',
            'travado': False,
            'versao': 0,
            'ia': '',
            'etapas': [],
            'pedido_em': None,
            'comecou_em': None,
            'meu': False,
        }
    ]
    assert client.get(f'/api/relatorios/{lote.id}').status_code == 404


def test_estado_nao_muda_na_mao(lote):
    relatorio = Relatorio.objects.create(lote=lote)
    with pytest.raises(AttributeError):
        relatorio.estado = 'pronto'


class AnalistaComParecer:
    """devolve um parecer como o do Claude, e guarda o que recebeu (para conferir a revisão)."""

    recebidos: list[LoteParaAnalise] = []

    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        AnalistaComParecer.recebidos.append(lote)
        yield Andamento(passo=1, total=2, agora='Pesquisando na internet: problemas do modelo')
        yield Resultado(
            (Achado('bom', 'ok', ''),), None, None, 0, 'teste', parecer={'resumo': 'ok', '_sessao': 's1'}
        )


def test_equipe_nao_usa_credito_e_pode_refazer_com_revisao(
    pedir, client, lote, nova_pessoa, settings, django_capture_on_commit_callbacks
):
    settings.IA_ANALISTA = 'modulos.relatorios.tests.test_relatorios.AnalistaComParecer'
    AnalistaComParecer.recebidos = []
    equipe = nova_pessoa('equipe')
    equipe.is_staff = True
    equipe.save()

    assert pedir(equipe, lote).status_code == 200  # sem crédito nenhum
    assert Relatorio.objects.get(lote=lote).estado == 'pronto'
    assert creditos.saldo(equipe.pk) == 0
    assert Relatorio.objects.get(lote=lote).conteudo['parecer']['resumo'] == 'ok'

    with django_capture_on_commit_callbacks(execute=True):
        r = client.post(
            f'/api/relatorios/{lote.id}/refazer',
            {'pergunta': 'olhe o para-brisa'},
            content_type='application/json',
        )
    assert r.json()['estado'] == 'na_fila'  # a resposta sai antes da fila rodar
    assert Relatorio.objects.get(lote=lote).estado == 'pronto'
    revisao = AnalistaComParecer.recebidos[-1]
    assert revisao.pergunta == 'olhe o para-brisa'
    assert revisao.anterior['_sessao'] == 's1'  # continua a mesma conversa


def test_quem_nao_e_equipe_nao_refaz(pedir, client, lote, nova_pessoa):
    ana = nova_pessoa('ana', relatorios=1)
    pedir(ana, lote)
    assert (
        client.post(f'/api/relatorios/{lote.id}/refazer', {}, content_type='application/json').status_code
        == 403
    )


def test_analise_recupera_foto_do_painel_pelo_id_original(
    pedir, lote, nova_pessoa, settings, tmp_path, monkeypatch
):
    banco = tmp_path / 'leilao.db'
    banco.touch()
    monkeypatch.setenv('PAINEL_BANCO', str(banco))
    lote.leilao.painel_id = 8211
    lote.leilao.save()
    foto = tmp_path / 'fotos' / '8211' / str(lote.numero) / 'original.jpg'
    foto.parent.mkdir(parents=True)
    foto.write_bytes(b'foto de teste')
    settings.IA_ANALISTA = 'modulos.relatorios.tests.test_relatorios.AnalistaComParecer'
    pedir(nova_pessoa(relatorios=1), lote)
    assert str(foto) in AnalistaComParecer.recebidos[-1].fotos


def test_na_fila_diz_a_verdade_sobre_a_espera(lote, settings):
    """Pedido que ninguém pegou: com vaga livre e mais de 45 s, a fila da IA está desligada (o 'pendente' de 06/12)."""
    from datetime import timedelta

    from django.utils import timezone

    from modulos.relatorios import consultas

    settings.IA_TRABALHADORES = 1
    rel = Relatorio.objects.create(lote=lote, pedido_em=timezone.now())
    assert 'Chamando a IA' in consultas.andamento(rel)['agora']

    Relatorio.objects.filter(pk=rel.pk).update(pedido_em=timezone.now() - timedelta(minutes=3))
    rel.refresh_from_db()
    assert 'fila da IA parece desligada' in consultas.andamento(rel)['agora']
    assert '3 min' in consultas.andamento(rel)['agora']
    assert consultas.andamento(rel)['travado'] is True


def test_ia_calada_avisa_que_pode_ter_parado(lote):
    from datetime import timedelta

    from django.utils import timezone

    from modulos.relatorios import consultas

    rel = Relatorio.objects.create(lote=lote, pedido_em=timezone.now())
    rel.comecar()
    rel.avancar(passo=3, total=14, agora='Pesquisando na internet: radiador sandero')
    rel.save()
    assert consultas.andamento(rel)['agora'] == 'Pesquisando na internet: radiador sandero'
    assert consultas.andamento(rel)['etapas'] == ['Começando']

    Relatorio.objects.filter(pk=rel.pk).update(atualizado_em=timezone.now() - timedelta(minutes=12))
    rel.refresh_from_db()
    agora = consultas.andamento(rel)['agora']
    assert agora.startswith('Sem notícia da IA há 12 min') and 'radiador sandero' in agora


def test_ia_que_parou_no_meio_pode_ser_pedida_de_novo(pedir, lote, nova_pessoa, settings):
    """Sistema desligado no meio da análise: o relatório não fica 'gerando' para sempre; pedir de novo
    devolve o crédito da rodada largada e começa outra."""
    from datetime import timedelta

    from django.utils import timezone

    ana = nova_pessoa('ana', relatorios=1)
    settings.IA_ANALISTA = 'modulos.relatorios.tests.test_relatorios.AnalistaQueQuebra'
    pedir(ana, lote)  # falha: crédito volta
    rel = Relatorio.objects.get(lote=lote)
    rel.tentar_de_novo()
    rel.save()
    rel.comecar()
    rel.save()  # "gerando" e o trabalhador morreu
    Relatorio.objects.filter(pk=rel.pk).update(atualizado_em=timezone.now() - timedelta(minutes=20))

    settings.IA_ANALISTA = 'integracoes.tests.analista_de_teste.AnalistaDeTeste'
    assert pedir(ana, lote).status_code == 200
    rel.refresh_from_db()
    assert rel.estado == 'pronto'
    assert creditos.saldo(ana.pk) == 0
