import os
D = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(D, 'patch_v6.py'), encoding='utf-8').read()
def rep(a, b):
    global s
    assert a in s, a[:100]; s = s.replace(a, b)

# substitui o bloco de textos (def fin ... fim do N_f)
a = s.index('def fin(col)'); b = s.index("rep(\"\"\"        put('K'")
NEW = r'''FX = lambda e: f'FIXED({e},0)'
L_f = ('=IF(X{i}=0,"sem referência","R$ "&' + FX('AG{i}') + '&CHAR(10)&"✔ BOM: no final de tudo você paga R$ "&' + FX(tot('AG')) +
       '&" (lance + 5% de comissão + taxa do leilão) = "&' + FX(f'{tot("AG")}/{base}*100') + '&"% da FIPE. Sobram R$ "&' + FX(f'X{{i}}-{tot("AG")}') +
       '&" de folga até o valor de carro de leilão (FIPE − 30%).")')
M_f = ('=IF(X{i}=0,"sem referência","R$ "&' + FX('AH{i}') + '&CHAR(10)&"≈ MÉDIO: no final de tudo você paga R$ "&' + FX(tot('AH')) +
       '&" (lance + 5% + taxa) = "&' + FX(f'{tot("AH")}/{base}*100') + '&"% da FIPE. Ainda abaixo do valor de carro de leilão, sobram R$ "&' + FX(f'X{{i}}-{tot("AH")}') + '&".")')
N_f = ('=IF(X{i}=0,"sem referência","R$ "&' + FX('AI{i}') + '&CHAR(10)&"⛔ TETO: no final de tudo você paga R$ "&' + FX(tot('AI')) +
       '&" (lance + 5% + taxa) = FIPE − 30%. Acima disso você paga mais do que um carro de leilão vale. Na Freitas os carros fecharam em ~"&' + FX('Premissas!$B$9*100') +
       '&"% da FIPE (R$ "&' + FX(f'{base}*Premissas!$B$9') + '&" de lance).")')

'''
s = s[:a] + NEW + s[b:]
rep(", ('AJ', 'Nº anúncios OLX'), ('AK', 'Frete até o RJ (R$)')]", ", ('AJ', 'Nº anúncios OLX')]")
rep("('AG', 'AK', 'NÚMEROS (uso interno)', '7F7F7F')]", "('AG', 'AJ', 'NÚMEROS (uso interno)', '7F7F7F')]")
rep("""        put('AK', '=Premissas!$B$10' if r.get('uf') == 'PR' else '=Premissas!$B$9', fmt=MONEY)""", "")
rep("ws.column_dimensions.group('AG', 'AK', hidden=True, outline_level=1)", "ws.column_dimensions.group('AG', 'AJ', hidden=True, outline_level=1)")
rep("ws.auto_filter.ref = f'A{HR}:AK{last}'", "ws.auto_filter.ref = f'A{HR}:AJ{last}'")
rep("Embaixo: quanto você paga no leilão (lance + 5% + taxa), quanto isso é da FIPE, a folga, e o total final com frete e transferência p/ o RJ.",
    "Embaixo: quanto você paga no final de tudo (lance + 5% de comissão + taxa do leilão), quanto isso é da FIPE e a folga.")
rep(""" ('Frete guincho SP -> RJ (R$) – só informativo', 1800, '#,##0', 'ESTIMATIVA. Não entra no lance máximo; só no "No final" embaixo de cada lance.'),
 ('Frete guincho PR (Curitiba) -> RJ (R$) – só informativo', 3000, '#,##0', 'ESTIMATIVA. Só para os lotes da Sodré no Paraná.'),
 ('Transferência + vistoria no RJ (R$) – só informativo', 1000, '#,##0', 'ESTIMATIVA: Detran-RJ + vistoria + despachante. Não entra no lance máximo.'),
""", "")
s = s.replace("'sheets_v6.py'", "'sheets_v7.py'").replace("'build_v6.py'", "'build_v7.py'")
open(os.path.join(D, 'patch_v7.py'), 'w', encoding='utf-8').write(s)
print('ok')
