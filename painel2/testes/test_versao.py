from app.dominio import versao

OPS = [{'modelo': 'Renegade Sport 1.8 4x2 Flex 16V Mec.', 'valor': 70000.0, 'confere': True},
       {'modelo': 'Renegade Longitude 1.8 4x2 Flex 16V Aut.', 'valor': 85000.0, 'confere': True},
       {'modelo': 'Renegade Trailhawk 2.0 4x4 TB Diesel Aut.', 'valor': 110000.0, 'confere': True}]

def test_sem_versao_usa_a_mais_barata_e_avisa():
    e = versao.escolher('JEEP/RENEGADE', OPS)
    assert e['valor'] == 70000.0 and e['incerta'] and e['faixa'] == (70000.0, 85000.0)   # diesel fora sem dica
    assert 'versão incerta' in versao.aviso(e)

def test_versao_no_titulo():
    e = versao.escolher('JEEP/RENEGADE LONGITUDE', OPS)
    assert e['modelo'].startswith('Renegade Longitude') and not e['incerta'] and versao.aviso(e) is None

def test_dica_da_pagina_diesel_e_cambio():
    assert versao.escolher('JEEP/RENEGADE', OPS, 'Combustível: Diesel')['valor'] == 110000.0
    assert versao.escolher('JEEP/RENEGADE AE', OPS)['valor'] == 85000.0

def test_siglas_vw():
    ops = [{'modelo': 'T-Cross Hig. 250 TSI 1.4 Flex 16V 5p Aut', 'valor': 100.0, 'confere': True},
           {'modelo': 'T-Cross Comfor. 200 TSI 1.0 Flex 5p Aut.', 'valor': 90.0, 'confere': True}]
    assert versao.escolher('VW/T CROSS HL TSI AE', ops)['valor'] == 100.0

def test_gasolina_tira_flex():
    ops = [{'modelo': 'Tucson 2.0 16V Flex Aut.', 'valor': 80.0, 'confere': True},
           {'modelo': 'Tucson 2.0 16V Aut.', 'valor': 85.0, 'confere': True}]
    assert versao.escolher('HYUNDAI/TUCSON', ops, 'Combustível: Gasolina')['valor'] == 85.0
