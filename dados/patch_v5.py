import os, re
D = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(D, 'sheets_v4.py'), encoding='utf-8').read()
def rep(a, b):
    global s
    assert a in s, a[:100]
    s = s.replace(a, b)

# 0) lances atualizados (29/11 à tarde)
rep("HR = 7\nsummary = []", """HR = 7
summary = []
import json as _json
_LA = _json.load(open(os.path.join(D, 'lances_atual.json'), encoding='utf-8'))
for (info, rows) in SHEETS:
    for r in rows:
        lk = r['link']
        if 'vipleiloes' in lk: k = _LA['vip'].get(str(r['lote']))
        elif 'freitas' in lk:
            m = _re.search(r'leilaoId=(\\d+)&loteNumero=(\\d+)', lk); k = _LA['freitas'].get(f'{m.group(1)}-{m.group(2)}')
        else:
            m = _re.search(r'/lote/(\\d+)/', lk); k = _LA['sodre'].get(m.group(1))
        if k: r['lance'] = k""")
# 1) Fase com 'Sem lance' (M1) e decisão tratando 'Sem lance'
rep("""put('K', f'=IF(X{i}=0,"Sem referência",IF(J{i}<=L{i},"Bom",IF(J{i}<=M{i},"Médio",IF(J{i}<=N{i},"Apertado","Ultrapassado"))))'""",
    """put('K', f'=IF(X{i}=0,"Sem referência",IF(NOT(ISNUMBER(J{i})),"Sem lance",IF(J{i}<=L{i},"Bom",IF(J{i}<=M{i},"Médio",IF(J{i}<=N{i},"Apertado","Ultrapassado")))))'""")
rep("""put('H', f'=IF(K{i}="Sem referência","—",""", """put('H', f'=IF(OR(K{i}="Sem referência",K{i}="Sem lance"),"—",""")
rep("FASES = [('Bom', 'C6EFCE'), ('Médio', 'FFEB9C'), ('Apertado', 'F8CBAD'), ('Ultrapassado', 'FFC7CE'), ('Sem referência', 'D9D9D9')]",
    "FASES = [('Bom', 'C6EFCE'), ('Médio', 'FFEB9C'), ('Apertado', 'F8CBAD'), ('Ultrapassado', 'FFC7CE'), ('Sem referência', 'D9D9D9'), ('Sem lance', 'D9D9D9')]")
# 2) usar B4 (mín. anúncios OLX) quando não há FIPE (B1)
rep("""put('W', f'=IF(ISNUMBER(O{i}),O{i},IF(P{i}="",0,P{i}))*Premissas!$B$3', fmt=MONEY)
        put('X', f'=IF(ISNUMBER(O{i}),O{i},IF(P{i}="",0,P{i}))-W{i}', fmt=MONEY)""",
    """put('W', f'=IF(ISNUMBER(O{i}),O{i},IF(AND(ISNUMBER(P{i}),Q{i}>=Premissas!$B$4),P{i},0))*Premissas!$B$3', fmt=MONEY)
        put('X', f'=IF(ISNUMBER(O{i}),O{i},IF(AND(ISNUMBER(P{i}),Q{i}>=Premissas!$B$4),P{i},0))-W{i}', fmt=MONEY)""")
# 3) agrupar só W:AE e deixar Gravidade (AF) visível (B5)
rep("ws.column_dimensions.group('W', 'AF', hidden=True, outline_level=1)",
    "ws.column_dimensions.group('W', 'AE', hidden=True, outline_level=1)\n    ws.column_dimensions['AF'].width = 16")
rep("('W', 'AF', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F')]",
    "('W', 'AE', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F'), ('AF', 'AF', 'DEFEITO', '404040')]")
# 4) Resumo com Utilitário (M2) e 'Sem dados' (B3)
rep("HH = ['Aba', 'Leilão (data e hora)', 'Carros', 'SUV', 'Caminhonete', 'Passeio', '✅ Disputar', '⚠️ Só até o máximo', '🤔 Só no lance bom', '❌ Deixar / Evitar', 'Página do leilão']",
    "HH = ['Aba', 'Leilão (data e hora)', 'Carros', 'SUV', 'Caminhonete', 'Passeio', 'Utilitário', '✅ Disputar', '⚠️ Só até o máximo', '🤔 Só no lance bom', '❌ Deixar / Evitar', 'Sem dados (—)', 'Página do leilão']")
rep("""        RS.cell(i, 7, f'=COUNTIFS({F},"{lab}",{Hc},"✅ Disputar")')
        RS.cell(i, 8, f'=COUNTIFS({F},"{lab}",{Hc},"⚠️ Só até o máximo")')
        RS.cell(i, 9, f'=COUNTIFS({F},"{lab}",{Hc},"🤔 Só no lance bom")')
        RS.cell(i, 10, f'=COUNTIFS({F},"{lab}",{Hc},"❌ Deixar")+COUNTIFS({F},"{lab}",{Hc},"❌ Evitar")')
        c = RS.cell(i, 11, info[6]); c.hyperlink = info[6]; c.font = linkf
        for j in range(1, 12):
            RS.cell(i, j).border = BORDER
            if 3 <= j <= 10: RS.cell(i, j).font = norm; RS.cell(i, j).alignment = center""",
"""        RS.cell(i, 7, f'=COUNTIFS({F},"{lab}",{Cc},"Utilitário")')
        RS.cell(i, 8, f'=COUNTIFS({F},"{lab}",{Hc},"✅ Disputar")')
        RS.cell(i, 9, f'=COUNTIFS({F},"{lab}",{Hc},"⚠️ Só até o máximo")')
        RS.cell(i, 10, f'=COUNTIFS({F},"{lab}",{Hc},"🤔 Só no lance bom")')
        RS.cell(i, 11, f'=COUNTIFS({F},"{lab}",{Hc},"❌ Deixar")+COUNTIFS({F},"{lab}",{Hc},"❌ Evitar")')
        RS.cell(i, 12, f'=COUNTIFS({F},"{lab}",{Hc},"—")')
        c = RS.cell(i, 13, info[6]); c.hyperlink = info[6]; c.font = linkf
        for j in range(1, 14):
            RS.cell(i, j).border = BORDER
            if 3 <= j <= 12: RS.cell(i, j).font = norm; RS.cell(i, j).alignment = center""")
rep("for j in range(3, 11):\n    RS.cell(endr + 1, j", "for j in range(3, 13):\n    RS.cell(endr + 1, j")
rep("for j, w in enumerate([10, 30, 8, 7, 12, 9, 11, 15, 14, 14, 62], 1)", "for j, w in enumerate([10, 30, 8, 7, 12, 9, 10, 11, 15, 14, 14, 10, 62], 1)")
# 5) aviso no Resumo com o histórico real de vendas
rep(" '6) Premissas (30% de desconto, 5% de comissão, limites das fases) ficam na aba \"Premissas\".']",
    """ '6) Premissas (30% de desconto, 5% de comissão, limites das fases) ficam na aba "Premissas".',
 '',
 'REFERÊNCIA REAL (Freitas, leilões de 24 a 27/11/2026, carros inteiros 2017+ comparados com a FIPE):',
 '   • 26 carros VENDIDOS: o lance final ficou em média (mediana) em 57% da FIPE (de 31% a 71%); 5 dos 26 passaram do nosso lance máximo.',
 '   • 54 carros CONDICIONAIS (banco ainda não aceitou): lance mediano de 52% da FIPE.',
 '   • Ou seja: nosso lance máximo (~63% da FIPE) está ACIMA do preço em que os carros costumam fechar. Na Freitas o lance INICIAL já começa perto disso porque o banco define o mínimo.']""")
open(os.path.join(D, 'sheets_v5.py'), 'w', encoding='utf-8').write(s)
print('ok')
