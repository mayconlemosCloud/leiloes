"""Parecer detalhado da ficha do lote (regra pura) e classificação de câmbio/motor+câmbio."""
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
