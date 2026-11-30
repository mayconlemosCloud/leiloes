import os
D = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(D, 'sheets_v5.py'), encoding='utf-8').read()
def rep(a, b):
    global s
    assert a in s, a[:100]
    s = s.replace(a, b)

P = 'Premissas!'
# colunas: L/M/N viram texto com justificativa; números ficam em AG/AH/AI; nº anúncios em AJ; Q vira exemplo OLX
rep("('L', 'LANCE BOM (até R$)'), ('M', 'LANCE MÉDIO (até R$)'), ('N', 'LANCE MÁXIMO (até R$)'),",
    "('L', 'LANCE BOM (até R$) – e por quê'), ('M', 'LANCE MÉDIO (até R$) – e por quê'), ('N', 'LANCE MÁXIMO (até R$) – e por quê'),")
rep("('Q', 'Nº anúncios OLX')", "('Q', 'Exemplo de anúncio na OLX (clique)')")
rep("('AD', 'Total gasto no lance máx. (R$)'), ('AE', 'Folga até o máximo (R$)'), ('AF', 'Gravidade do defeito')]",
    "('AD', 'Total gasto no lance máx. (R$)'), ('AE', 'Folga até o máximo (R$)'), ('AF', 'Gravidade do defeito'),\n        ('AG', 'Lance bom (nº)'), ('AH', 'Lance médio (nº)'), ('AI', 'Lance máximo (nº)'), ('AJ', 'Nº anúncios OLX'), ('AK', 'Frete até o RJ (R$)')]")
rep("WID = {'A': 7, 'B': 34, 'C': 12, 'D': 10, 'E': 9, 'F': 20, 'G': 8, 'H': 17, 'I': 70, 'J': 12, 'K': 13, 'L': 13, 'M': 13, 'N': 14,\n       'O': 12, 'P': 14, 'Q': 9,",
    "WID = {'A': 7, 'B': 34, 'C': 12, 'D': 10, 'E': 9, 'F': 20, 'G': 8, 'H': 17, 'I': 60, 'J': 12, 'K': 13, 'L': 34, 'M': 34, 'N': 38,\n       'O': 12, 'P': 14, 'Q': 22,")
rep("('W', 'AE', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F'), ('AF', 'AF', 'DEFEITO', '404040')]",
    "('W', 'AE', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F'), ('AF', 'AF', 'DEFEITO', '404040'), ('AG', 'AK', 'NÚMEROS (uso interno)', '7F7F7F')]")

base = "(X{i}/(1-Premissas!$B$3))"
def tot(col): return f"({col}{{i}}*(1+Premissas!$B$5)+Z{{i}}+AA{{i}})"
def fin(col): return f"({tot(col)}+AK{{i}}+Premissas!$B$11)"
FX = lambda e: f'FIXED({e},0)'
L_f = ('=IF(X{i}=0,"sem referência","R$ "&' + FX('AG{i}') + '&CHAR(10)&"✔ BOM: você paga no leilão R$ "&' + FX(tot('AG')) +
       '&" (lance + 5% + taxa) = "&' + FX(f'{tot("AG")}/{base}*100') + '&"% da FIPE. Sobram R$ "&' + FX(f'X{{i}}-{tot("AG")}') +
       '&" de folga até o valor de leilão."&CHAR(10)&"No final, com frete e transferência p/ RJ: R$ "&' + FX(fin('AG')) + ')')
M_f = ('=IF(X{i}=0,"sem referência","R$ "&' + FX('AH{i}') + '&CHAR(10)&"≈ MÉDIO: você paga no leilão R$ "&' + FX(tot('AH')) +
       '&" = "&' + FX(f'{tot("AH")}/{base}*100') + '&"% da FIPE. Ainda abaixo do valor de leilão, sobram R$ "&' + FX(f'X{{i}}-{tot("AH")}') +
       '&"."&CHAR(10)&"No final, com frete e transferência p/ RJ: R$ "&' + FX(fin('AH')) + ')')
N_f = ('=IF(X{i}=0,"sem referência","R$ "&' + FX('AI{i}') + '&CHAR(10)&"⛔ TETO: lance + 5% + taxa = R$ "&' + FX(tot('AI')) +
       '&" = FIPE − 30%. Acima disso você paga mais do que um carro de leilão vale. Na Freitas os carros fecharam em ~"&' + FX('Premissas!$B$12*100') +
       '&"% da FIPE (R$ "&' + FX(f'{base}*Premissas!$B$12') + '&" de lance)."&CHAR(10)&"No final, com frete e transferência p/ RJ: R$ "&' + FX(fin('AI')) + ')')

rep("""        put('K', f'=IF(X{i}=0,"Sem referência",IF(NOT(ISNUMBER(J{i})),"Sem lance",IF(J{i}<=L{i},"Bom",IF(J{i}<=M{i},"Médio",IF(J{i}<=N{i},"Apertado","Ultrapassado")))))', Font(name=AR, bold=True, size=10), al=center)
        put('L', f'=N{i}*Premissas!$B$7', Font(name=AR, bold=True, size=11, color='006100'), MONEY, center, PatternFill('solid', fgColor='E2EFDA'))
        put('M', f'=N{i}*Premissas!$B$8', Font(name=AR, bold=True, size=11, color='7F6000'), MONEY, center, PatternFill('solid', fgColor='FFF2CC'))
        put('N', f'=MAX(0,(X{i}-Z{i}-AA{i})/(1+Premissas!$B$5))', Font(name=AR, bold=True, size=12, color='833C0B'), MONEY, center, PatternFill('solid', fgColor='FBE5D6'))""",
f"""        put('K', f'=IF(X{{i}}=0,"Sem referência",IF(NOT(ISNUMBER(J{{i}})),"Sem lance",IF(J{{i}}<=AG{{i}},"Bom",IF(J{{i}}<=AH{{i}},"Médio",IF(J{{i}}<=AI{{i}},"Apertado","Ultrapassado")))))', Font(name=AR, bold=True, size=10), al=center)
        put('L', f'{L_f}', Font(name=AR, bold=True, size=9, color='006100'), None, vtop, PatternFill('solid', fgColor='E2EFDA'))
        put('M', f'{M_f}', Font(name=AR, bold=True, size=9, color='7F6000'), None, vtop, PatternFill('solid', fgColor='FFF2CC'))
        put('N', f'{N_f}', Font(name=AR, bold=True, size=9, color='833C0B'), None, vtop, PatternFill('solid', fgColor='FBE5D6'))
        put('AG', f'=AI{{i}}*Premissas!$B$7', fmt=MONEY)
        put('AH', f'=AI{{i}}*Premissas!$B$8', fmt=MONEY)
        put('AI', f'=MAX(0,(X{{i}}-Z{{i}}-AA{{i}})/(1+Premissas!$B$5))', fmt=MONEY)
        put('AJ', r['olxn'], blue)
        put('AK', '=Premissas!$B$10' if r.get('uf') == 'PR' else '=Premissas!$B$9', fmt=MONEY)""")
rep("        put('Q', r['olxn'], Font(name=AR, size=9), al=center)",
    """        ex = EXEMPLOS.get(ex_key(r, srcn, nome))
        if ex:
            c = put('Q', f"R$ {ex[1]:,.0f}".replace(',', '.') + f" · {ex[2]:,.0f} km".replace(',', '.') + f"\\n{ex[3].title()[:40]}\\n(ver anúncio · {r['olxn'] or ex[4]} anúncios)", Font(name=AR, size=9, color='0563C1', underline='single'), al=center)
            c.hyperlink = ex[0]
        else:
            put('Q', 'sem anúncio parecido', Font(name=AR, size=9, color='7F7F7F'), al=center)""")
rep("IF(AND(ISNUMBER(P{i}),Q{i}>=Premissas!$B$4),P{i},0))*Premissas!$B$3'", "IF(AND(ISNUMBER(P{i}),AJ{i}>=Premissas!$B$4),P{i},0))*Premissas!$B$3'")
rep("IF(AND(ISNUMBER(P{i}),Q{i}>=Premissas!$B$4),P{i},0))-W{i}'", "IF(AND(ISNUMBER(P{i}),AJ{i}>=Premissas!$B$4),P{i},0))-W{i}'")
rep("put('AB', f'=N{i}*Premissas!$B$5', fmt=MONEY)", "put('AB', f'=AI{i}*Premissas!$B$5', fmt=MONEY)")
rep("put('AD', f'=N{i}+AC{i}', fmt=MONEY)", "put('AD', f'=AI{i}+AC{i}', fmt=MONEY)")
rep("put('AE', f'=N{i}-J{i}', fmt=MONEY)", "put('AE', f'=AI{i}-J{i}', fmt=MONEY)")
rep("        ws.row_dimensions[i].height = 62", "        ws.row_dimensions[i].height = 105")
rep("    ws.column_dimensions['AF'].width = 16", "    ws.column_dimensions['AF'].width = 16\n    ws.column_dimensions.group('AG', 'AK', hidden=True, outline_level=1)")
rep("ws.auto_filter.ref = f'A{HR}:AF{last}'", "ws.auto_filter.ref = f'A{HR}:AK{last}'")
rep("    ws.cell(HR, CI('N')).comment = Comment('Lance máximo = (FIPE - 30%) menos os custos do leilão (taxa do lote + 5% de comissão). Lance + custos = FIPE - 30%.', 'Análise')",
    """    ws.cell(HR, CI('N')).comment = Comment('Lance máximo = (FIPE - 30%) menos os custos do leilão (taxa do lote + 5% de comissão). Lance + custos = FIPE - 30%.', 'Análise')
    ws.cell(HR, CI('L')).comment = Comment('BOM = 70% do lance máximo. Embaixo: quanto você paga no leilão (lance + 5% + taxa), quanto isso é da FIPE, a folga, e o total final com frete e transferência p/ o RJ.', 'Análise')
    ws.cell(HR, CI('M')).comment = Comment('MÉDIO = 85% do lance máximo. Mesmo raciocínio do bom, com margem menor.', 'Análise')
    ws.cell(HR, CI('Q')).comment = Comment('Um anúncio real da OLX/SP do mesmo modelo e ano, com preço perto da mediana. Coletado em 29/11/2026; o anúncio pode sair do ar.', 'Análise')""")
# helpers de exemplo
rep("HR = 7\nsummary = []", """HR = 7
summary = []
EXEMPLOS = _json.load(open(os.path.join(D, 'olx_exemplos.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'olx_exemplos.json')) else {}
from olx_q import q_for as _qfor
VIPQ = {204:'onix plus 1.0 2026',217:'onix plus 1.0 2026',207:'voyage 1.0 2023',208:'kwid zen 2026',214:'kwid zen 2024',221:'kwid zen 2025',173:'kwid zen 2025',
 212:'fastback impetus hybrid 2026',218:'mobi trekking 2024',222:'mobi like 2024',229:'mobi like 2026',230:'mobi like 2026',37:'mobi like 2020',179:'mobi like 2023',198:'mobi like 2023',
 228:'tera comfort 2026',236:'kangoo e-tech',237:'cronos drive 1.3 automatico 2025',241:'hb20 comfort 1.0 2026',14:'hb20s 1.6 2015',136:'hb20 1.0 comfort 2017',39:'ka se 1.0 2020',131:'ka se 1.0 2020',
 180:'ka se 1.0 2019',51:'arrizo 5 rts 2021',80:'voyage 1.0 2020',81:'logan authentique 2016',100:'ram 3500 longhorn 2022',113:'versa 1.6 2016',162:'toro freedom 1.8 2019',165:'onix lt 1.0 2024',
 183:'onix lt 1.0 2016',302:'elantra 2.0 2015'}
def ex_key(r, srcn, nome):
    if srcn == 'VIP': return VIPQ.get(r['lote'])
    y = int(str(r['ano']).split('/')[-1]); q, m = _qfor(r['veic'])
    k = f'{q} {y}'
    return {'amarok se 4x4 2019': 'amarok se 2019', 'versa v-drive 2021': 'versa v-drive 1.0 2021'}.get(k, k)""")
# hack: _json precisa estar importado antes
rep("HR = 7\nsummary = []\nEXEMPLOS", "import json as _json\nHR = 7\nsummary = []\nEXEMPLOS")
open(os.path.join(D, 'sheets_v6.py'), 'w', encoding='utf-8').write(s)

# premissas: frete/transferência/referência de venda (só informativos)
b = open(os.path.join(D, 'build_v5.py'), encoding='utf-8').read()
def repb(a, c):
    global b
    assert a in b, a[:100]; b = b.replace(a, c)
repb(""" ('Fase MÉDIO: lance até X% do lance máximo', 0.85, '0%', 'Entre o bom e este limite o lance é médio. Acima disso, até o lance máximo, é apertado.'),
]""", """ ('Fase MÉDIO: lance até X% do lance máximo', 0.85, '0%', 'Entre o bom e este limite o lance é médio. Acima disso, até o lance máximo, é apertado.'),
 ('Frete guincho SP -> RJ (R$) – só informativo', 1800, '#,##0', 'ESTIMATIVA. Não entra no lance máximo; só no "No final" embaixo de cada lance.'),
 ('Frete guincho PR (Curitiba) -> RJ (R$) – só informativo', 3000, '#,##0', 'ESTIMATIVA. Só para os lotes da Sodré no Paraná.'),
 ('Transferência + vistoria no RJ (R$) – só informativo', 1000, '#,##0', 'ESTIMATIVA: Detran-RJ + vistoria + despachante. Não entra no lance máximo.'),
 ('Referência: lance de venda típico na Freitas (% da FIPE)', 0.57, '0%', 'Mediana dos 26 carros VENDIDOS na Freitas de 24 a 27/11/2026 (inteiros, 2017+).'),
]""")
repb("P['A10'] = 'Como o lance máximo é calculado'; P['A10'].font = bold", "P['A14'] = 'Como o lance máximo é calculado'; P['A14'].font = bold")
repb("for i, t in enumerate(notes, start=11)", "for i, t in enumerate(notes, start=15)")
repb("P['A19'] = 'Fontes'; P['A19'].font = bold", "P['A23'] = 'Fontes'; P['A23'].font = bold")
repb("for i, t in enumerate(fontes, start=20)", "for i, t in enumerate(fontes, start=24)")
a = b.index('# ---------- abas por LEILOEIRO (todos os carros) ----------'); c = b.index('# ---------- Colunas extras ----------')
b = b[:a] + s + b[c:]
open(os.path.join(D, 'build_v6.py'), 'w', encoding='utf-8').write(b)
print('ok')
