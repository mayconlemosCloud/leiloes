import os, re
D = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(D, 'build_v8.py'), encoding='utf-8').read()
def rep(a, b):
    global s
    assert a in s, a[:110]; s = s.replace(a, b)

# premissas novas (linhas 13 a 16) e deslocar notas/fontes
rep(" ('Referência: lance de venda típico na Freitas (% da FIPE)', 0.57, '0%', 'Mediana dos 26 carros VENDIDOS na Freitas de 24 a 27/11/2026 (inteiros, 2017+).'),\n]",
    """ ('Referência: lance de venda típico na Freitas (% da FIPE)', 0.57, '0%', 'Mediana dos 26 carros VENDIDOS na Freitas de 24 a 27/11/2026 (inteiros, 2017+).'),
 ('Chineses – ajuste extra exposição ALTA', 0.05, '0%', 'SUVs, híbridos/elétricos e sedãs médios: onde BYD, GWM, Chery, GAC e Leapmotor mais derrubam preço. Somado ao desconto do perfil.'),
 ('Chineses – ajuste extra exposição MÉDIA', 0.02, '0%', 'Picapes médias e compactos turbo/sedãs: efeito indireto.'),
 ('Chineses – ajuste extra exposição BAIXA', 0.00, '0%', 'Carros de entrada e picapes pequenas: chineses quase não brigam aqui.'),
 ('Chineses – extra se o modelo JÁ está caindo', 0.03, '0%', 'Quando a FIPE caiu 5%+ em 6 meses, o 0 km baixou 4%+, ou o usado vale 88%+ do 0 km.'),
]""")
rep("P['A14'] = 'Como o lance máximo é calculado'; P['A14'].font = bold", "P['A18'] = 'Como o lance máximo é calculado'; P['A18'].font = bold")
rep("for i, t in enumerate(notes, start=15)", "for i, t in enumerate(notes, start=19)")
rep("P['A24'] = 'Fontes'; P['A24'].font = bold", "P['A29'] = 'Fontes'; P['A29'].font = bold")
rep("for i, t in enumerate(fontes, start=25)", "for i, t in enumerate(fontes, start=30)")
rep(" 'Frete, transferência e reparo NÃO entram.", " 'CARROS CHINESES: cada carro recebe um ajuste extra (linhas 13 a 16) somado ao desconto do perfil, conforme a exposição do segmento aos chineses e se a FIPE/0 km já está caindo. Para desligar, ponha 0%.',\n 'Frete, transferência e reparo NÃO entram.")
# colunas
rep("('AK', 'Desconto do carro (%) – pode editar'), ('AL', 'Perfil de desconto')]",
    "('AK', 'Desconto total do carro (%) – pode editar'), ('AL', 'Perfil de desconto'),\n        ('AM', '🇨🇳 Carros chineses e mercado (FIPE 6 meses, 0 km)'), ('AN', 'Exposição aos chineses'), ('AO', 'Já está caindo?'), ('AP', 'Ajuste chineses (%)')]")
rep("('AG', 'AL', 'NÚMEROS E DESCONTO DO CARRO', '7F7F7F')]", "('AG', 'AL', 'NÚMEROS E DESCONTO DO CARRO', '7F7F7F'), ('AM', 'AM', 'CARROS CHINESES', 'C00000'), ('AN', 'AP', 'AJUSTE CHINÊS', '7F7F7F')]")
rep("ws.auto_filter.ref = f'A{HR}:AL{last}'", "ws.auto_filter.ref = f'A{HR}:AP{last}'")
rep("ws.column_dimensions.group('AG', 'AL', hidden=True, outline_level=1)",
    "ws.column_dimensions.group('AG', 'AL', hidden=True, outline_level=1)\n    ws.column_dimensions['AM'].width = 60\n    ws.column_dimensions.group('AN', 'AP', hidden=True, outline_level=1)")
rep("c = put('AK', f'=IFERROR(INDEX(Premissas!$B$3:$B$6,MATCH(AL{i},Premissas!$A$3:$A$6,0)),Premissas!$B$4)',",
    "c = put('AK', f'=IFERROR(INDEX(Premissas!$B$3:$B$6,MATCH(AL{i},Premissas!$A$3:$A$6,0)),Premissas!$B$4)+AP{i}',")
rep("        put('AL', _perf, Font(name=AR, size=9))",
    """        put('AL', _perf, Font(name=AR, size=9))
        _tk = ('V' + str(r['lote'])) if 'vipleiloes' in r['link'] else (('F' + '-'.join(_re.search(r'leilaoId=(\\d+)&loteNumero=(\\d+)', r['link']).groups())) if 'freitas' in r['link'] else ('S' + '-'.join(_re.search(r'leilao/(\\d+)/lote/(\\d+)', r['link']).groups())))
        _exp, _risk, _txt, _q6 = chines.analisar(nome, tipo(nome), int(str(r['ano']).split('/')[-1]), TREND.get(_tk))
        c = put('AM', _txt, Font(name=AR, size=9, color='7F0000'))
        if _risk == 'Sim': c.fill = PatternFill('solid', fgColor='FCE4D6')
        put('AN', _exp, al=center)
        put('AO', _risk, al=center)
        put('AP', f'=IF(AN{i}="Alta",Premissas!$B$13,IF(AN{i}="Média",Premissas!$B$14,Premissas!$B$15))+IF(AO{i}="Sim",Premissas!$B$16,0)', fmt='0%', al=center)""")
rep("HR = 7\nsummary = []", "import chines\nTREND = _json.load(open(os.path.join(D, 'fipe_trend.json'), encoding='utf-8'))\nHR = 7\nsummary = []")
# texto do lance máximo mostra o ajuste
rep('= FIPE − "&FIXED(AK{i}*100,0)&"% ("&MID(AL{i},12,40)&"). Acima disso',
    '= FIPE − "&FIXED(AK{i}*100,0)&"% ("&MID(AL{i},12,40)&IF(AP{i}>0," + "&FIXED(AP{i}*100,0)&"% por causa dos chineses","")&"). Acima disso')
rep("Comment('Lance máximo = (FIPE menos o desconto do carro) menos os custos do leilão (taxa do lote + 5% de comissão). Desconto: limpo 25%, mecânico 30%, sinistro/blindado 35%, grave/estrutural 40% (aba Premissas).', 'Análise')",
    "Comment('Lance máximo = (FIPE menos o desconto do carro) menos os custos do leilão (taxa do lote + 5% de comissão). Desconto = perfil (limpo 25%, mecânico 30%, sinistro/blindado 35%, grave/estrutural 40%) + ajuste dos chineses (0 a 8%). Tudo na aba Premissas.', 'Análise')")
open(os.path.join(D, 'build_v9.py'), 'w', encoding='utf-8').write(s)
print('ok')
