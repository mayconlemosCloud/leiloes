"""Parecer detalhado da ficha do lote (regra pura) e classificação de câmbio/motor+câmbio."""
import time
from app.dominio import ficha
from app.dominio.parecer import parecer


def linha(**k):
    base = dict(titulo='VW/NIVUS', ano='2025/2026', status='', nota=8, fipe=100000.0, modelo_fipe='Nivus', taxa=2400.0,
                desconto_aplicado=0.2, perfil_desconto='Desconto – Carro limpo', ajuste_chines=0,
                lance_bom=50000, lance_medio=60000, lance_maximo=70000, revenda='Alta', km=20000, mercado={})
    base.update(k); return base


def test_motor_e_cambio_e_cambio_sozinho_nao_sao_mais_bom():
    assert ficha.perfil('motor e cambio danificados – Pequena Monta')[0] == 'Grave (motor)'
    assert ficha.perfil('cambio danificado – Pequena Monta')[0] == 'Mecânico/elétrico'
    assert ficha.perfil('Cambio: Automatico – Danificado – Média Monta')[0] == 'Mecânico/elétrico'
    assert ficha.perfil('sem chave – Pequena Monta')[0] == 'Leve'


def test_parecer_carro_bom():
    p = parecer(linha(defeitos='sem chave – Pequena Monta', documento='documentos em até 45 dias úteis'))
    assert p['veredito']['tom'] == 'bom'
    textos = ' '.join(i['txt'] for s in p['secoes'] for i in s['itens'])
    assert 'sem chave' in textos and 'Pequena monta' in textos and '45 dias' in textos
    conta = next(s for s in p['secoes'] if s['titulo'] == 'A conta')['itens']
    assert any('R$ 75.900' in i['txt'] for i in conta)          # 70.000 × 1,05 + 2.400 (sem frete/reparo)


def test_parecer_motor_e_roubo():
    p = parecer(linha(nota=3, defeitos='motor e cambio danificado – Média Monta. – roubo', documento='Normal'))
    assert p['veredito']['tom'] == 'ruim' and 'R$ 50.000' in p['veredito']['texto']
    defs = p['secoes'][0]['itens']
    assert defs[0]['risco'] == 'alto' and defs[0]['txt'].startswith('motor e câmbio')
    assert not any(d['txt'].startswith('motor danificado') for d in defs)      # não repete
    docs = next(s for s in p['secoes'] if s['titulo'] == 'Documento e procedência')['itens']
    assert any('roubo/furto' in d['txt'] for d in docs)


def test_parecer_compara_com_carro_de_leilao_anunciado():
    p = parecer(linha(defeitos='Pequena Monta', mercado={'leilao': {'mediana': 90000, 'n': 6}, 'comum': {'mediana': 110000, 'n': 12}}))
    txt = ' '.join(i['txt'] for s in p['secoes'] for i in s['itens'])
    assert '10% acima da FIPE' in txt and 'sobram R$ 14.100' in txt


def test_parecer_sem_fipe():
    p = parecer(linha(fipe=None, lance_bom=None, lance_medio=None, lance_maximo=None, defeitos=''))
    assert p['veredito']['titulo'] == 'Sem conta ainda'


def test_parecer_profundo_substitui_a_analise(app, lotes8204):
    """a IA escolhe campos e versão; o valor FIPE vem da tabela e o lance sai da regra."""
    r = next(x for x in app.analise.tabela(8204) if x.get('fipe') and x.get('modelo_fipe'))
    n = r['lote']

    class Fipe:
        def detalhe(self, titulo, ano, modelo, veiculo='carro'): return dict(valor=100000.0, modelo=modelo)
    app.parecer_ia.fipe = Fipe()
    app.parecer_ia.aplicar(8204, n, {'analise': {'modelo_fipe': 'Versao X', 'taxa': 1000, 'nota': 8, 'perfil_desconto': 'Desconto – Carro limpo', 'lance_maximo': 1}}, 'IA')
    a = app.analise.ler(8204, n)
    assert a['modelo_fipe'] == 'Versao X' and a['fipe'] == 100000 and a['nota'] == 8 and a['origem'] == 'ia'
    assert a['lance_maximo'] > 50000


def test_favoritos_usam_o_mesmo_caminho_com_a_olx(app, lotes8204):
    """na fila, cada lote pede as buscas da OLX e a IA só roda depois que as duas chegam."""
    n = app.analise.tabela(8204)[0]['lote']

    class IA:
        nome = 'falsa'
        def parecer_profundo(self, dados, fotos=()): return {'resumo': 'ok'}
    app.parecer_ia.ia = IA()
    app.parecer_ia.pedir_lista(8204, [n], olx=True)
    for _ in range(50):
        if app.parecer_ia.aguardando_olx(8204): break
        time.sleep(0.1)
    assert [x['lote'] for x in app.parecer_ia.aguardando_olx(8204)] == [n]
    assert app.parecer_ia.ler(8204, n)['salvo'] is None
    app.mercado.receber(8204, n, [], 'https://www.olx.com.br/x?q=a')
    app.mercado.receber(8204, n, [], 'https://www.olx.com.br/x?q=a&doc=3')
    for _ in range(80):
        if app.parecer_ia.ler(8204, n)['salvo']: break
        time.sleep(0.1)
    assert app.parecer_ia.ler(8204, n)['salvo'] and not app.parecer_ia.aguardando_olx(8204)


def test_analisar_agora_sai_da_fila_sem_parar_os_outros(app, lotes8204):
    feitos = []

    class IA:
        nome = 'falsa'
        def parecer_profundo(self, dados, fotos=()):
            time.sleep(0.3); feitos.append(int(dados.split(':', 1)[0].replace('Lote ', ''))); return {'resumo': 'ok'}
    app.parecer_ia.ia = IA()
    ns = [r['lote'] for r in app.analise.tabela(8204)][:3]
    f = app.parecer_ia.pedir_lista(8204, ns)
    app.parecer_ia.furar_fila(8204, ns[2])
    for _ in range(100):
        if not f['rodando'] and len(feitos) == 3: break
        time.sleep(0.1)
    assert sorted(feitos) == sorted(ns) and f['total'] == 2 and f['feitos'] == 2


def test_conferir_de_novo_leva_a_pergunta_para_a_ia(app, lotes8204):
    visto = []

    class IA:
        nome = 'falsa'
        def parecer_profundo(self, dados, fotos=()): visto.append(dados); return {'resumo': 'revisto'}
    app.parecer_ia.ia = IA()
    n = app.analise.tabela(8204)[0]['lote']
    app.parecer_ia.pedir(8204, n, pergunta='tem radiador?')
    for _ in range(50):
        if app.parecer_ia.ler(8204, n)['salvo']: break
        time.sleep(0.1)
    assert 'REVISÃO PEDIDA' in visto[0] and app.parecer_ia.ler(8204, n)['salvo']['parecer']['_pergunta'] == 'tem radiador?'


def test_revisao_continua_a_mesma_sessao_da_analise(app, lotes8204):
    sessoes = []

    class IA:
        nome = 'falsa'
        def parecer_profundo(self, dados, fotos=(), sessao=None): sessoes.append(sessao); return {'resumo': 'ok', '_sessao': 'abc'}
    app.parecer_ia.ia = IA()
    n = app.analise.tabela(8204)[0]['lote']
    for pergunta in ('', 'confira'):
        app.parecer_ia.pedir(8204, n, pergunta=pergunta)
        for _ in range(50):
            if app.parecer_ia.ler(8204, n)['pedido']['estado'] == 'pronto': break
            time.sleep(0.1)
    assert sessoes == [None, 'abc']
