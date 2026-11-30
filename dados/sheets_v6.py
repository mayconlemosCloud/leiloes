# ---------- abas por LEILOEIRO (todos os carros) ----------
import re as _re
import opiniao
from openpyxl.styles import Border, Side
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import column_index_from_string as CI
thin = Side(style='thin', color='D0D0D0'); BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal='center', vertical='center', wrap_text=True)
vtop = Alignment(vertical='center', wrap_text=True)

SUV = r'COMPASS|PULSE|FASTBACK|TERA|KICKS|T-CROSS|NIVUS|TIGGO|XC40|XC 40|VELAR|CACTUS|TRACKER|CRETA|DUSTER|ECOSPORT|HR-V|RENEGADE|TUCSON|SPORTAGE|2008|3008|AIRCROSS'
PICKUP = r'TORO|RAMPAGE|RAM 3500|AMAROK|SAVEIRO|STRADA|HILUX|S10|RANGER|MONTANA|OROCH|L200|FRONTIER'
UTIL = r'KANGOO|FIORINO|MASTER|SPRINTER|DOBLO|PARTNER'
def tipo(nome):
    u = nome.upper()
    if _re.search(PICKUP, u): return 'Caminhonete'
    if _re.search(SUV, u): return 'SUV'
    if _re.search(UTIL, u): return 'Utilitário'
    return 'Passeio'

# coluna -> título
COLS = [('A', 'Lote'), ('B', 'Carro'), ('C', 'Tipo'), ('D', 'Ano'), ('E', 'KM'), ('F', 'Leilão (data e hora)'),
        ('G', 'Nota (0 a 10)'), ('H', 'Decisão rápida'), ('I', 'Minha opinião'),
        ('J', 'Lance atual (R$)'), ('K', 'Fase do lance atual'), ('L', 'LANCE BOM (até R$) – e por quê'), ('M', 'LANCE MÉDIO (até R$) – e por quê'), ('N', 'LANCE MÁXIMO (até R$) – e por quê'),
        ('O', 'FIPE (R$)'), ('P', 'Mercado OLX – mediana dos anúncios (R$)'), ('Q', 'Exemplo de anúncio na OLX (clique)'), ('R', 'Modelo FIPE usado (para conferir)'),
        ('S', 'Revenda'), ('T', 'Defeitos declarados pelo leiloeiro'), ('U', 'Documento'), ('V', 'Pátio'),
        ('W', '30% a menos (R$)'), ('X', 'FIPE - 30% (R$)'), ('Y', 'OLX - 30% (R$)'), ('Z', 'Taxa do lote (R$)'), ('AA', 'Outros custos adm. (R$)'),
        ('AB', 'Comissão 5% (R$)'), ('AC', 'Custos do leilão (R$)'), ('AD', 'Total gasto no lance máx. (R$)'), ('AE', 'Folga até o máximo (R$)'), ('AF', 'Gravidade do defeito'),
        ('AG', 'Lance bom (nº)'), ('AH', 'Lance médio (nº)'), ('AI', 'Lance máximo (nº)'), ('AJ', 'Nº anúncios OLX'), ('AK', 'Frete até o RJ (R$)')]
WID = {'A': 7, 'B': 34, 'C': 12, 'D': 10, 'E': 9, 'F': 20, 'G': 8, 'H': 17, 'I': 60, 'J': 12, 'K': 13, 'L': 34, 'M': 34, 'N': 38,
       'O': 12, 'P': 14, 'Q': 22, 'R': 28, 'S': 9, 'T': 45, 'U': 14, 'V': 18}
GROUPS = [('A', 'F', 'O CARRO', '1F3864'), ('G', 'I', 'MINHA ANÁLISE', '375623'), ('J', 'N', 'LANCES', '833C0B'),
          ('O', 'R', 'VALOR DO CARRO (confira)', '2F5597'), ('S', 'V', 'O QUE SABER', '404040'),
          ('W', 'AE', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F'), ('AF', 'AF', 'DEFEITO', '404040'), ('AG', 'AK', 'NÚMEROS (uso interno)', '7F7F7F')]
DECIS = [('✅ Disputar', 'C6EFCE', '006100'), ('⚠️ Só até o máximo', 'FFEB9C', '7F6000'), ('🤔 Só no lance bom', 'FCE4D6', '833C0B'),
         ('❌ Deixar', 'FFC7CE', '9C0006'), ('❌ Evitar', 'FFC7CE', '9C0006')]
FASES = [('Bom', 'C6EFCE'), ('Médio', 'FFEB9C'), ('Apertado', 'F8CBAD'), ('Ultrapassado', 'FFC7CE'), ('Sem referência', 'D9D9D9'), ('Sem lance', 'D9D9D9')]
TIPOS = [('SUV', 'DDEBF7'), ('Caminhonete', 'FCE4D6'), ('Utilitário', 'EDEDED'), ('Passeio', 'FFFFFF')]

LEILOEIROS = [('VIP Leilões', 'VIP', 'Vicente Paulo / Erico Sobral', 'https://www.vipleiloes.com.br/'),
              ('Freitas Leiloeiro', 'Freitas', 'Sérgio Villa Nova de Freitas', 'https://www.freitasleiloeiro.com.br/'),
              ('Sodré Santoro', 'Sodré', 'Luiz Fernando de Abreu Sodré Santoro', 'https://www.sodresantoro.com.br/veiculos/lotes')]
def label_ev(info):
    name, leil, desc, dt, leiloeiro, modal, evlink = info
    d, h = dt.split(' '); hh = h[:5].replace(':00', 'h').replace(':', 'h')
    curto = desc.split('(')[0].strip()
    return f'{d[:5]} {hh} – {curto}'

import json as _json
HR = 7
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
    return {'amarok se 4x4 2019': 'amarok se 2019', 'versa v-drive 2021': 'versa v-drive 1.0 2021'}.get(k, k)
import json as _json
_LA = _json.load(open(os.path.join(D, 'lances_atual.json'), encoding='utf-8'))
for (info, rows) in SHEETS:
    for r in rows:
        lk = r['link']
        if 'vipleiloes' in lk: k = _LA['vip'].get(str(r['lote']))
        elif 'freitas' in lk:
            m = _re.search(r'leilaoId=(\d+)&loteNumero=(\d+)', lk); k = _LA['freitas'].get(f'{m.group(1)}-{m.group(2)}')
        else:
            m = _re.search(r'/lote/(\d+)/', lk); k = _LA['sodre'].get(m.group(1))
        if k: r['lance'] = k
for (leil_nome, prefix, leiloeiros_of, site) in LEILOEIROS:
    evs = [(info, rows) for (info, rows) in SHEETS if info[1] == leil_nome]
    if not evs: continue
    srcn = prefix
    ws = wb.create_sheet(prefix)
    ws.sheet_view.zoomScale = 90
    ws['A1'] = f'{leil_nome}  •  todos os carros analisados ({sum(len(r) for _, r in evs)})'; ws['A1'].font = Font(name=AR, bold=True, size=14, color='1F3864')
    ws['A2'] = '🔗 Site do leiloeiro'; ws['A2'].hyperlink = site; ws['A2'].font = linkf
    ws['C2'] = 'Leilões nesta aba:'; ws['C2'].font = bold
    col = 4
    for info, rows in evs:
        c = ws.cell(2, col, f'{label_ev(info)} ({len(rows)})'); c.hyperlink = info[6]; c.font = linkf
        col += 2 if col < 6 else 1
    ws['I3'] = 'Como ler: Nota alta + fase "Bom/Médio" = disputar. Use o filtro (setinha) em Tipo, Leilão, Decisão ou Revenda. Clique no nº do lote para abrir o anúncio.'
    ws['I3'].font = Font(name=AR, italic=True, size=9, color='595959')
    ws['I4'] = '← Voltar ao Resumo'; ws['I4'].hyperlink = Hyperlink(ref='I4', location="'Resumo'!A1"); ws['I4'].font = linkf
    for a, b, t, cor in GROUPS:
        ws.merge_cells(f'{a}{HR-1}:{b}{HR-1}')
        c = ws[f'{a}{HR-1}']; c.value = t; c.font = Font(name=AR, bold=True, color='FFFFFF', size=10); c.fill = PatternFill('solid', fgColor=cor); c.alignment = center
    for colL, h in COLS:
        j = CI(colL); c = ws.cell(HR, j, h); c.font = Font(name=AR, bold=True, color='FFFFFF', size=10); c.alignment = center
        c.fill = PatternFill('solid', fgColor=next(g[3] for g in GROUPS if CI(g[0]) <= j <= CI(g[1])))
    ws.row_dimensions[HR].height = 36
    allrows = []
    for info, rows in evs:
        for r in rows:
            nome = opiniao.nome_limpo(r, srcn)
            nota, txt, liq, dp = opiniao.avaliar(r, srcn, nome)
            allrows.append((info, r, nome, nota, txt, liq, dp))
    allrows.sort(key=lambda x: -x[3])   # melhores primeiro (use o filtro de Leilão para separar)
    for i, (info, r, nome, nota, txt, liq, dp) in enumerate(allrows, start=HR + 1):
        def put(cl, v, font=norm, fmt=None, al=None, fill=None):
            c = ws[f'{cl}{i}']; c.value = v; c.font = font; c.border = BORDER
            if fmt: c.number_format = fmt
            c.alignment = al or vtop
            if fill: c.fill = fill
            return c
        c = put('A', r['lote'], linkf, al=center); c.hyperlink = r['link']
        put('B', nome, Font(name=AR, bold=True, size=11))
        put('C', tipo(nome), Font(name=AR, bold=True, size=10), al=center)
        put('D', r['ano'], al=center)
        put('E', r['km'], fmt='#,##0', al=center)
        c = put('F', label_ev(info), Font(name=AR, size=9, color='0563C1', underline='single'), al=center); c.hyperlink = info[6]
        put('G', nota, Font(name=AR, bold=True, size=12), '0.0', center)
        put('H', f'=IF(OR(K{i}="Sem referência",K{i}="Sem lance"),"—",IF(K{i}="Ultrapassado","❌ Deixar",IF(G{i}>=7,IF(K{i}="Apertado","⚠️ Só até o máximo","✅ Disputar"),IF(G{i}>=5,IF(K{i}="Bom","🤔 Só no lance bom","❌ Deixar"),"❌ Evitar"))))',
            Font(name=AR, bold=True, size=10), al=center)
        put('I', txt, Font(name=AR, size=10))
        put('J', r['lance'], Font(name=AR, bold=True, size=11, color='0000FF'), MONEY, center)
        put('K', f'=IF(X{i}=0,"Sem referência",IF(NOT(ISNUMBER(J{i})),"Sem lance",IF(J{i}<=AG{i},"Bom",IF(J{i}<=AH{i},"Médio",IF(J{i}<=AI{i},"Apertado","Ultrapassado")))))', Font(name=AR, bold=True, size=10), al=center)
        put('L', f'=IF(X{i}=0,"sem referência","R$ "&FIXED(AG{i},0)&CHAR(10)&"✔ BOM: você paga no leilão R$ "&FIXED((AG{i}*(1+Premissas!$B$5)+Z{i}+AA{i}),0)&" (lance + 5% + taxa) = "&FIXED((AG{i}*(1+Premissas!$B$5)+Z{i}+AA{i})/(X{i}/(1-Premissas!$B$3))*100,0)&"% da FIPE. Sobram R$ "&FIXED(X{i}-(AG{i}*(1+Premissas!$B$5)+Z{i}+AA{i}),0)&" de folga até o valor de leilão."&CHAR(10)&"No final, com frete e transferência p/ RJ: R$ "&FIXED(((AG{i}*(1+Premissas!$B$5)+Z{i}+AA{i})+AK{i}+Premissas!$B$11),0))', Font(name=AR, bold=True, size=9, color='006100'), None, vtop, PatternFill('solid', fgColor='E2EFDA'))
        put('M', f'=IF(X{i}=0,"sem referência","R$ "&FIXED(AH{i},0)&CHAR(10)&"≈ MÉDIO: você paga no leilão R$ "&FIXED((AH{i}*(1+Premissas!$B$5)+Z{i}+AA{i}),0)&" = "&FIXED((AH{i}*(1+Premissas!$B$5)+Z{i}+AA{i})/(X{i}/(1-Premissas!$B$3))*100,0)&"% da FIPE. Ainda abaixo do valor de leilão, sobram R$ "&FIXED(X{i}-(AH{i}*(1+Premissas!$B$5)+Z{i}+AA{i}),0)&"."&CHAR(10)&"No final, com frete e transferência p/ RJ: R$ "&FIXED(((AH{i}*(1+Premissas!$B$5)+Z{i}+AA{i})+AK{i}+Premissas!$B$11),0))', Font(name=AR, bold=True, size=9, color='7F6000'), None, vtop, PatternFill('solid', fgColor='FFF2CC'))
        put('N', f'=IF(X{i}=0,"sem referência","R$ "&FIXED(AI{i},0)&CHAR(10)&"⛔ TETO: lance + 5% + taxa = R$ "&FIXED((AI{i}*(1+Premissas!$B$5)+Z{i}+AA{i}),0)&" = FIPE − 30%. Acima disso você paga mais do que um carro de leilão vale. Na Freitas os carros fecharam em ~"&FIXED(Premissas!$B$12*100,0)&"% da FIPE (R$ "&FIXED((X{i}/(1-Premissas!$B$3))*Premissas!$B$12,0)&" de lance)."&CHAR(10)&"No final, com frete e transferência p/ RJ: R$ "&FIXED(((AI{i}*(1+Premissas!$B$5)+Z{i}+AA{i})+AK{i}+Premissas!$B$11),0))', Font(name=AR, bold=True, size=9, color='833C0B'), None, vtop, PatternFill('solid', fgColor='FBE5D6'))
        put('AG', f'=AI{i}*Premissas!$B$7', fmt=MONEY)
        put('AH', f'=AI{i}*Premissas!$B$8', fmt=MONEY)
        put('AI', f'=MAX(0,(X{i}-Z{i}-AA{i})/(1+Premissas!$B$5))', fmt=MONEY)
        put('AJ', r['olxn'], blue)
        put('AK', '=Premissas!$B$10' if r.get('uf') == 'PR' else '=Premissas!$B$9', fmt=MONEY)
        put('O', r['fipe'] if r['fipe'] else 'sem FIPE', Font(name=AR, bold=True, size=11, color='1F3864'), MONEY, center, PatternFill('solid', fgColor='DDEBF7'))
        put('P', r['olx'], Font(name=AR, bold=True, size=11, color='1F3864'), MONEY, center, PatternFill('solid', fgColor='DDEBF7'))
        ex = EXEMPLOS.get(ex_key(r, srcn, nome))
        if ex:
            c = put('Q', f"R$ {ex[1]:,.0f}".replace(',', '.') + f" · {ex[2]:,.0f} km".replace(',', '.') + f"\n{ex[3].title()[:40]}\n(ver anúncio · {r['olxn'] or ex[4]} anúncios)", Font(name=AR, size=9, color='0563C1', underline='single'), al=center)
            c.hyperlink = ex[0]
        else:
            put('Q', 'sem anúncio parecido', Font(name=AR, size=9, color='7F7F7F'), al=center)
        put('R', r['fmod'], Font(name=AR, size=9, color='404040'))
        put('S', liq, al=center)
        put('T', r['obs'], Font(name=AR, size=9, color='404040'))
        put('U', dp, Font(name=AR, size=9), al=center)
        put('V', r['patio'], Font(name=AR, size=9), al=center)
        put('W', f'=IF(ISNUMBER(O{i}),O{i},IF(AND(ISNUMBER(P{i}),AJ{i}>=Premissas!$B$4),P{i},0))*Premissas!$B$3', fmt=MONEY)
        put('X', f'=IF(ISNUMBER(O{i}),O{i},IF(AND(ISNUMBER(P{i}),AJ{i}>=Premissas!$B$4),P{i},0))-W{i}', fmt=MONEY)
        put('Y', f'=IF(P{i}="","",P{i}*(1-Premissas!$B$3))', fmt=MONEY)
        put('Z', r['desp'], blue, MONEY)
        put('AA', '=Premissas!$B$6', fmt=MONEY)
        put('AB', f'=AI{i}*Premissas!$B$5', fmt=MONEY)
        put('AC', f'=Z{i}+AA{i}+AB{i}', fmt=MONEY)
        put('AD', f'=AI{i}+AC{i}', fmt=MONEY)
        put('AE', f'=AI{i}-J{i}', fmt=MONEY)
        put('AF', r['cat'])
        ws.row_dimensions[i].height = 105
    last = HR + len(allrows)
    for colL, _ in COLS: ws.column_dimensions[colL].width = WID.get(colL, 12)
    ws.column_dimensions.group('W', 'AE', hidden=True, outline_level=1)
    ws.column_dimensions['AF'].width = 16
    ws.column_dimensions.group('AG', 'AK', hidden=True, outline_level=1)
    ws.freeze_panes = f'C{HR+1}'
    ws.auto_filter.ref = f'A{HR}:AK{last}'
    ws.conditional_formatting.add(f'G{HR+1}:G{last}', ColorScaleRule(start_type='num', start_value=1, start_color='F8696B', mid_type='num', mid_value=5.5, mid_color='FFEB84', end_type='num', end_value=10, end_color='63BE7B'))
    for t, bg, fg in DECIS:
        ws.conditional_formatting.add(f'H{HR+1}:H{last}', FormulaRule(formula=[f'$H{HR+1}="{t}"'], fill=PatternFill('solid', fgColor=bg), font=Font(color=fg, bold=True)))
    for t, bg in FASES:
        ws.conditional_formatting.add(f'K{HR+1}:K{last}', FormulaRule(formula=[f'$K{HR+1}="{t}"'], fill=PatternFill('solid', fgColor=bg)))
    for t, bg in TIPOS:
        ws.conditional_formatting.add(f'C{HR+1}:C{last}', FormulaRule(formula=[f'$C{HR+1}="{t}"'], fill=PatternFill('solid', fgColor=bg)))
    ws.conditional_formatting.add(f'S{HR+1}:S{last}', FormulaRule(formula=[f'$S{HR+1}="Alta"'], font=Font(color='006100', bold=True)))
    ws.conditional_formatting.add(f'S{HR+1}:S{last}', FormulaRule(formula=[f'$S{HR+1}="Baixa"'], font=Font(color='9C0006', bold=True)))
    ws.cell(HR, CI('C')).comment = Comment('SUV, Caminhonete (picape), Passeio (hatch/sedã/minivan) ou Utilitário (furgão). Use o filtro.', 'Análise')
    ws.cell(HR, CI('G')).comment = Comment('Minha nota para o carro (0 a 10): defeitos declarados, km, idade, revenda e documento. Não depende do lance.', 'Análise')
    ws.cell(HR, CI('H')).comment = Comment('Junta a nota com a fase do lance atual. Muda sozinho quando você atualizar o lance atual (coluna J).', 'Análise')
    ws.cell(HR, CI('J')).comment = Comment('Valor do lote em 29/11/2026. Atualize durante a disputa e veja a fase/decisão mudar.', 'Análise')
    ws.cell(HR, CI('N')).comment = Comment('Lance máximo = (FIPE - 30%) menos os custos do leilão (taxa do lote + 5% de comissão). Lance + custos = FIPE - 30%.', 'Análise')
    ws.cell(HR, CI('L')).comment = Comment('BOM = 70% do lance máximo. Embaixo: quanto você paga no leilão (lance + 5% + taxa), quanto isso é da FIPE, a folga, e o total final com frete e transferência p/ o RJ.', 'Análise')
    ws.cell(HR, CI('M')).comment = Comment('MÉDIO = 85% do lance máximo. Mesmo raciocínio do bom, com margem menor.', 'Análise')
    ws.cell(HR, CI('Q')).comment = Comment('Um anúncio real da OLX/SP do mesmo modelo e ano, com preço perto da mediana. Coletado em 29/11/2026; o anúncio pode sair do ar.', 'Análise')
    summary.append((prefix, leil_nome, evs, HR + 1, last, len(allrows)))

# ---------- Resumo ----------
RS['A1'] = 'Leilões de carros de banco/financeira – SP e PR (coletado em 29/11/2026)'; RS['A1'].font = Font(name=AR, bold=True, size=14, color='1F3864')
RS['A2'] = 'Uma aba por leiloeiro, com TODOS os carros analisados. Clique no nome para abrir.'; RS['A2'].font = Font(name=AR, italic=True, size=10)
HH = ['Aba', 'Leilão (data e hora)', 'Carros', 'SUV', 'Caminhonete', 'Passeio', 'Utilitário', '✅ Disputar', '⚠️ Só até o máximo', '🤔 Só no lance bom', '❌ Deixar / Evitar', 'Sem dados (—)', 'Página do leilão']
for j, h in enumerate(HH, 1):
    c = RS.cell(4, j, h); c.font = hf; c.fill = hdr; c.alignment = center
i = 5
for (prefix, leil_nome, evs, r0, r1, n) in summary:
    for info, rows in evs:
        lab = label_ev(info); s = f"'{prefix}'!"
        F = f"{s}$F${r0}:$F${r1}"; Hc = f"{s}$H${r0}:$H${r1}"; Cc = f"{s}$C${r0}:$C${r1}"
        c = RS.cell(i, 1, prefix); c.hyperlink = Hyperlink(ref=f'A{i}', location=f"'{prefix}'!A1"); c.font = linkf
        RS.cell(i, 2, lab).font = norm
        RS.cell(i, 3, f'=COUNTIF({F},"{lab}")')
        RS.cell(i, 4, f'=COUNTIFS({F},"{lab}",{Cc},"SUV")')
        RS.cell(i, 5, f'=COUNTIFS({F},"{lab}",{Cc},"Caminhonete")')
        RS.cell(i, 6, f'=COUNTIFS({F},"{lab}",{Cc},"Passeio")')
        RS.cell(i, 7, f'=COUNTIFS({F},"{lab}",{Cc},"Utilitário")')
        RS.cell(i, 8, f'=COUNTIFS({F},"{lab}",{Hc},"✅ Disputar")')
        RS.cell(i, 9, f'=COUNTIFS({F},"{lab}",{Hc},"⚠️ Só até o máximo")')
        RS.cell(i, 10, f'=COUNTIFS({F},"{lab}",{Hc},"🤔 Só no lance bom")')
        RS.cell(i, 11, f'=COUNTIFS({F},"{lab}",{Hc},"❌ Deixar")+COUNTIFS({F},"{lab}",{Hc},"❌ Evitar")')
        RS.cell(i, 12, f'=COUNTIFS({F},"{lab}",{Hc},"—")')
        c = RS.cell(i, 13, info[6]); c.hyperlink = info[6]; c.font = linkf
        for j in range(1, 14):
            RS.cell(i, j).border = BORDER
            if 3 <= j <= 12: RS.cell(i, j).font = norm; RS.cell(i, j).alignment = center
        i += 1
endr = i - 1
RS.cell(endr + 1, 1, 'Total').font = bold
for j in range(3, 13):
    RS.cell(endr + 1, j, f'=SUM({L(j)}5:{L(j)}{endr})').font = bold; RS.cell(endr + 1, j).alignment = center
RS.cell(endr + 3, 1, 'Como usar').font = bold
avisos = ['1) Abra a aba do leiloeiro (VIP, Freitas ou Sodré). Os carros vêm do melhor para o pior pela minha nota.',
 '2) Filtre pela setinha do cabeçalho: Tipo (SUV / Caminhonete / Passeio / Utilitário), Leilão (data e hora), Decisão ou Revenda.',
 '3) Nota (cor) + Decisão rápida + Minha opinião. Lance BOM (verde), MÉDIO (amarelo) e MÁXIMO (laranja) mostram até onde ir.',
 '4) Durante a disputa, digite o lance atual na coluna J: a fase e a decisão mudam sozinhas.',
 '5) As contas (FIPE, 30%, OLX, custos) estão escondidas à direita: clique no "+" em cima das colunas para ver.',
 '6) Premissas (30% de desconto, 5% de comissão, limites das fases) ficam na aba "Premissas".',
 '',
 'REFERÊNCIA REAL (Freitas, leilões de 24 a 27/11/2026, carros inteiros 2017+ comparados com a FIPE):',
 '   • 26 carros VENDIDOS: o lance final ficou em média (mediana) em 57% da FIPE (de 31% a 71%); 5 dos 26 passaram do nosso lance máximo.',
 '   • 54 carros CONDICIONAIS (banco ainda não aceitou): lance mediano de 52% da FIPE.',
 '   • Ou seja: nosso lance máximo (~63% da FIPE) está ACIMA do preço em que os carros costumam fechar. Na Freitas o lance INICIAL já começa perto disso porque o banco define o mínimo.']
for k, t in enumerate(avisos): RS.cell(endr + 4 + k, 1, t).font = norm
for j, w in enumerate([10, 30, 8, 7, 12, 9, 10, 11, 15, 14, 14, 10, 62], 1): RS.column_dimensions[L(j)].width = w
RS.row_dimensions[4].height = 32

