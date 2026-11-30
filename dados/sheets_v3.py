# ---------- abas de leilão (layout de decisão) ----------
import opiniao
from openpyxl.utils import column_index_from_string as openpyxl_col
from openpyxl.styles import Border, Side
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule
thin = Side(style='thin', color='D0D0D0'); BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal='center', vertical='center', wrap_text=True)
vtop = Alignment(vertical='center', wrap_text=True)

# grupos de colunas (faixa de cima)
GROUPS = [('A', 'D', 'O CARRO', '1F3864'), ('E', 'G', 'MINHA ANÁLISE', '375623'), ('H', 'L', 'LANCES', '833C0B'),
          ('M', 'P', 'O QUE SABER', '404040'), ('Q', 'AD', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F')]
H = ['Lote', 'Carro', 'Ano', 'KM',
     'Nota (0 a 10)', 'Decisão rápida', 'Minha opinião',
     'Lance atual (R$)', 'Fase do lance atual', 'LANCE BOM (até R$)', 'LANCE MÉDIO (até R$)', 'LANCE MÁXIMO (até R$)',
     'Revenda', 'Defeitos declarados pelo leiloeiro', 'Documento', 'Pátio',
     'FIPE = 100% (R$)', 'Modelo FIPE usado', '30% a menos (R$)', 'FIPE - 30% (R$)', 'OLX mediana (R$)', 'Nº anúncios OLX',
     'OLX - 30% (R$)', 'Taxa do lote (R$)', 'Outros custos adm. (R$)', 'Comissão 5% (R$)', 'Custos do leilão (R$)',
     'Total gasto no lance máx. (R$)', 'Folga até o máximo (R$)', 'Gravidade do defeito']
W = [7, 34, 10, 9, 8, 17, 70, 12, 13, 13, 13, 14, 9, 45, 14, 18] + [12] * 14
DECIS = [('✅ Disputar', 'C6EFCE', '006100'), ('⚠️ Só até o máximo', 'FFEB9C', '7F6000'), ('🤔 Só no lance bom', 'FCE4D6', '833C0B'),
         ('❌ Deixar', 'FFC7CE', '9C0006'), ('❌ Evitar', 'FFC7CE', '9C0006')]
FASES = [('Bom', 'C6EFCE'), ('Médio', 'FFEB9C'), ('Apertado', 'F8CBAD'), ('Ultrapassado', 'FFC7CE'), ('Sem referência', 'D9D9D9')]
summary = []; ALL = []
HR = 6  # linha do cabeçalho
for (info, rows) in SHEETS:
    name, leil, desc, dt, leiloeiro, modal, evlink = info
    srcn = 'VIP' if name.startswith('VIP') else ('Freitas' if name.startswith('Freitas') else 'Sodré')
    ws = wb.create_sheet(name)
    ws.sheet_view.zoomScale = 90
    ws['A1'] = f'{leil}  •  {desc}'; ws['A1'].font = Font(name=AR, bold=True, size=14, color='1F3864')
    ws['A2'] = f'📅 {dt}     👤 Leiloeiro: {leiloeiro}     🖥 {modal}'; ws['A2'].font = Font(name=AR, size=10, color='404040')
    ws['A3'] = '🔗 Página do leilão'; ws['A3'].hyperlink = evlink; ws['A3'].font = linkf
    ws['G3'] = '← Voltar ao Resumo'; ws['G3'].hyperlink = Hyperlink(ref='G3', location="'Resumo'!A1"); ws['G3'].font = linkf
    ws['G2'] = 'Como ler: Nota alta + fase "Bom/Médio" = disputar. Clique no nº do lote para abrir o anúncio.'; ws['G2'].font = Font(name=AR, italic=True, size=9, color='595959')
    for a, b, t, cor in GROUPS:
        ws.merge_cells(f'{a}{HR-1}:{b}{HR-1}')
        c = ws[f'{a}{HR-1}']; c.value = t; c.font = Font(name=AR, bold=True, color='FFFFFF', size=10); c.fill = PatternFill('solid', fgColor=cor); c.alignment = center
    for j, h in enumerate(H, 1):
        c = ws.cell(HR, j, h); c.font = Font(name=AR, bold=True, color='FFFFFF', size=10); c.alignment = center
        col = L(j)
        cor = next(g[3] for g in GROUPS if openpyxl_col(g[0]) <= j <= openpyxl_col(g[1]))
        c.fill = PatternFill('solid', fgColor=cor)
    ws.row_dimensions[HR].height = 36
    out = []
    for r in rows:
        nome = opiniao.nome_limpo(r, srcn)
        nota, txt, liq, dp = opiniao.avaliar(r, srcn, nome)
        out.append((nota, r, nome, txt, liq, dp))
    out.sort(key=lambda x: -x[0])   # melhores primeiro
    for i, (nota, r, nome, txt, liq, dp) in enumerate(out, start=HR + 1):
        def put(col, v, font=norm, fmt=None, al=None, fill=None):
            c = ws[f'{col}{i}']; c.value = v; c.font = font; c.border = BORDER
            if fmt: c.number_format = fmt
            c.alignment = al or vtop
            if fill: c.fill = fill
            return c
        c = put('A', r['lote'], linkf, al=center); c.hyperlink = r['link']
        put('B', nome, Font(name=AR, bold=True, size=11))
        put('C', r['ano'], al=center)
        put('D', r['km'], fmt='#,##0', al=center)
        put('E', nota, Font(name=AR, bold=True, size=12), '0.0', center)
        put('F', f'=IF(I{i}="Sem referência","—",IF(I{i}="Ultrapassado","❌ Deixar",IF(E{i}>=7,IF(I{i}="Apertado","⚠️ Só até o máximo","✅ Disputar"),IF(E{i}>=5,IF(I{i}="Bom","🤔 Só no lance bom","❌ Deixar"),"❌ Evitar"))))',
            Font(name=AR, bold=True, size=10), al=center)
        put('G', txt, Font(name=AR, size=10))
        put('H', r['lance'], Font(name=AR, bold=True, size=11, color='0000FF'), MONEY, center)
        put('I', f'=IF(T{i}=0,"Sem referência",IF(H{i}<=J{i},"Bom",IF(H{i}<=K{i},"Médio",IF(H{i}<=L{i},"Apertado","Ultrapassado"))))', Font(name=AR, bold=True, size=10), al=center)
        put('J', f'=L{i}*Premissas!$B$7', Font(name=AR, bold=True, size=11, color='006100'), MONEY, center, PatternFill('solid', fgColor='E2EFDA'))
        put('K', f'=L{i}*Premissas!$B$8', Font(name=AR, bold=True, size=11, color='7F6000'), MONEY, center, PatternFill('solid', fgColor='FFF2CC'))
        put('L', f'=MAX(0,(T{i}-X{i}-Y{i})/(1+Premissas!$B$5))', Font(name=AR, bold=True, size=12, color='833C0B'), MONEY, center, PatternFill('solid', fgColor='FBE5D6'))
        put('M', liq, al=center)
        put('N', r['obs'], Font(name=AR, size=9, color='404040'))
        put('O', dp, Font(name=AR, size=9), al=center)
        put('P', r['patio'], Font(name=AR, size=9), al=center)
        put('Q', r['fipe'], blue, MONEY)
        put('R', r['fmod'], Font(name=AR, size=9))
        put('S', f'=IF(Q{i}="",IF(U{i}="",0,U{i}),Q{i})*Premissas!$B$3', fmt=MONEY)
        put('T', f'=IF(Q{i}="",IF(U{i}="",0,U{i}),Q{i})-S{i}', fmt=MONEY)
        put('U', r['olx'], blue, MONEY)
        put('V', r['olxn'], blue)
        put('W', f'=IF(U{i}="","",U{i}*(1-Premissas!$B$3))', fmt=MONEY)
        put('X', r['desp'], blue, MONEY)
        put('Y', '=Premissas!$B$6', fmt=MONEY)
        put('Z', f'=L{i}*Premissas!$B$5', fmt=MONEY)
        put('AA', f'=X{i}+Y{i}+Z{i}', fmt=MONEY)
        put('AB', f'=L{i}+AA{i}', fmt=MONEY)
        put('AC', f'=L{i}-H{i}', fmt=MONEY)
        put('AD', r['cat'])
        ws.row_dimensions[i].height = 62
        ALL.append(dict(sheet=name, row=i, nota=nota, nome=nome, ano=r['ano'], lote=r['lote'], link=r['link'], dt=dt, leil=leil,
                        base=(r['fipe'] or r['olx'] or 0), lance=r['lance'], desp=r['desp'], cat=r['cat'], txt=txt))
    last = HR + len(out)
    for j, w in enumerate(W, 1): ws.column_dimensions[L(j)].width = w
    ws.column_dimensions.group('Q', 'AD', hidden=True, outline_level=1)
    ws.freeze_panes = f'C{HR+1}'
    ws.auto_filter.ref = f'A{HR}:{L(len(H))}{last}'
    ws.conditional_formatting.add(f'E{HR+1}:E{last}', ColorScaleRule(start_type='num', start_value=1, start_color='F8696B', mid_type='num', mid_value=5.5, mid_color='FFEB84', end_type='num', end_value=10, end_color='63BE7B'))
    for t, bg, fg in DECIS:
        ws.conditional_formatting.add(f'F{HR+1}:F{last}', FormulaRule(formula=[f'$F{HR+1}="{t}"'], fill=PatternFill('solid', fgColor=bg), font=Font(color=fg, bold=True)))
    for t, bg in FASES:
        ws.conditional_formatting.add(f'I{HR+1}:I{last}', FormulaRule(formula=[f'$I{HR+1}="{t}"'], fill=PatternFill('solid', fgColor=bg)))
    ws.conditional_formatting.add(f'M{HR+1}:M{last}', FormulaRule(formula=[f'$M{HR+1}="Alta"'], font=Font(color='006100', bold=True)))
    ws.conditional_formatting.add(f'M{HR+1}:M{last}', FormulaRule(formula=[f'$M{HR+1}="Baixa"'], font=Font(color='9C0006', bold=True)))
    ws.cell(HR, 5).comment = Comment('Minha nota para o carro (0 a 10), olhando defeitos declarados, km, idade, revenda e documento. Não depende do lance.', 'Análise')
    ws.cell(HR, 6).comment = Comment('Junta a nota com a fase do lance atual. Muda sozinho quando você atualizar o lance atual (coluna H).', 'Análise')
    ws.cell(HR, 8).comment = Comment('Valor do lote em 29/11/2026. Atualize durante a disputa e veja a fase/decisão mudar.', 'Análise')
    ws.cell(HR, 12).comment = Comment('Lance máximo = (FIPE - 30%) menos os custos do leilão (taxa do lote + 5% de comissão). Lance + custos = FIPE - 30%.', 'Análise')
    summary.append((name, leil, desc, dt, leiloeiro, evlink, HR + 1, last, len(out)))

# ---------- Melhores oportunidades ----------
MB = wb.create_sheet('⭐ Melhores', 1)
MB.sheet_view.zoomScale = 90
MB['A1'] = '⭐ Melhores oportunidades (nota 7 ou mais, lance atual ainda na fase Bom ou Médio)'; MB['A1'].font = Font(name=AR, bold=True, size=14, color='375623')
MB['A2'] = 'Ordenado pela minha nota. Os valores puxam das abas de cada leilão: se você mudar o lance atual lá, aqui atualiza.'; MB['A2'].font = Font(name=AR, italic=True, size=10)
HM = ['Nota', 'Carro', 'Ano', 'Leilão', 'Data / hora', 'Lote', 'Lance atual (R$)', 'Fase', 'Decisão', 'LANCE BOM (até)', 'LANCE MÉDIO (até)', 'LANCE MÁXIMO (até)', 'Minha opinião']
WM = [7, 34, 10, 26, 16, 7, 12, 12, 17, 13, 13, 14, 80]
for j, h in enumerate(HM, 1):
    c = MB.cell(4, j, h); c.font = Font(name=AR, bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='375623'); c.alignment = center
def fase_py(a):
    base = a['base']; t = base * 0.7; lm = max(0, (t - a['desp']) / 1.05)
    return 'Bom' if a['lance'] <= lm * 0.7 else 'Médio' if a['lance'] <= lm * 0.85 else 'Apertado' if a['lance'] <= lm else 'Ultra'
best = [a for a in ALL if a['nota'] >= 7 and a['base'] and fase_py(a) in ('Bom', 'Médio')]
best.sort(key=lambda a: (-a['nota'], a['lance'] / max(1, a['base'])))
for k, a in enumerate(best[:40], start=5):
    s = f"'{a['sheet']}'!"; i = a['row']
    vals = [(f'={s}E{i}', '0.0'), (a['nome'], None), (a['ano'], None), (a['sheet'], None), (a['dt'], None), (a['lote'], None), (f'={s}H{i}', MONEY), (f'={s}I{i}', None),
            (f'={s}F{i}', None), (f'={s}J{i}', MONEY), (f'={s}K{i}', MONEY), (f'={s}L{i}', MONEY), (a['txt'], None)]
    for j, (v, fmt) in enumerate(vals, 1):
        c = MB.cell(k, j, v); c.font = norm; c.border = BORDER; c.alignment = vtop if j in (2, 13) else center
        if fmt: c.number_format = fmt
    MB.cell(k, 1).font = Font(name=AR, bold=True, size=12); MB.cell(k, 2).font = Font(name=AR, bold=True, size=11)
    MB.cell(k, 4).hyperlink = Hyperlink(ref=f'D{k}', location=f"'{a['sheet']}'!A{i}"); MB.cell(k, 4).font = linkf
    MB.cell(k, 6).hyperlink = a['link']; MB.cell(k, 6).font = linkf
    for j, cor in ((10, 'E2EFDA'), (11, 'FFF2CC'), (12, 'FBE5D6')): MB.cell(k, j).fill = PatternFill('solid', fgColor=cor); MB.cell(k, j).font = Font(name=AR, bold=True)
    MB.row_dimensions[k].height = 48
lastb = 4 + min(40, len(best))
for j, w in enumerate(WM, 1): MB.column_dimensions[L(j)].width = w
MB.freeze_panes = 'C5'
MB.conditional_formatting.add(f'A5:A{lastb}', ColorScaleRule(start_type='num', start_value=7, start_color='FFEB84', end_type='num', end_value=10, end_color='63BE7B'))
for t, bg, fg in DECIS:
    MB.conditional_formatting.add(f'I5:I{lastb}', FormulaRule(formula=[f'$I5="{t}"'], fill=PatternFill('solid', fgColor=bg), font=Font(color=fg, bold=True)))
for t, bg in FASES:
    MB.conditional_formatting.add(f'H5:H{lastb}', FormulaRule(formula=[f'$H5="{t}"'], fill=PatternFill('solid', fgColor=bg)))

# ---------- Resumo ----------
RS['A1'] = 'Leilões de carros de banco/financeira – SP e PR (coletado em 29/11/2026)'; RS['A1'].font = Font(name=AR, bold=True, size=14, color='1F3864')
RS['A2'] = 'Comece pela aba "⭐ Melhores". Em cada aba de leilão os carros estão do melhor para o pior (pela minha nota).'; RS['A2'].font = Font(name=AR, italic=True, size=10)
HH = ['Aba', 'Leiloeiro', 'Leilão', 'Data / hora', 'Carros', '✅ Disputar', '⚠️ Só até o máximo', '🤔 Só no lance bom', '❌ Deixar / Evitar', 'Página do leilão']
for j, h in enumerate(HH, 1):
    c = RS.cell(4, j, h); c.font = hf; c.fill = hdr; c.alignment = center
for i, (name, leil, desc, dt, leiloeiro, evlink, r0, r1, n) in enumerate(summary, start=5):
    c = RS.cell(i, 1, name); c.hyperlink = Hyperlink(ref=f'A{i}', location=f"'{name}'!A1"); c.font = linkf
    for j, v in enumerate([leil, desc, dt, n], 2): RS.cell(i, j, v).font = norm
    rngF = f"'{name}'!$F${r0}:$F${r1}"
    RS.cell(i, 6, f'=COUNTIF({rngF},"✅ Disputar")').font = norm
    RS.cell(i, 7, f'=COUNTIF({rngF},"⚠️ Só até o máximo")').font = norm
    RS.cell(i, 8, f'=COUNTIF({rngF},"🤔 Só no lance bom")').font = norm
    RS.cell(i, 9, f'=COUNTIF({rngF},"❌ Deixar")+COUNTIF({rngF},"❌ Evitar")').font = norm
    c = RS.cell(i, 10, evlink); c.hyperlink = evlink; c.font = linkf
    for j in range(1, 11): RS.cell(i, j).border = BORDER
endr = 4 + len(summary)
RS.cell(endr + 1, 1, 'Total').font = bold
for j in (5, 6, 7, 8, 9):
    RS.cell(endr + 1, j, f'=SUM({L(j)}5:{L(j)}{endr})').font = bold
RS.cell(endr + 3, 1, 'Como usar').font = bold
avisos = ['1) Abra "⭐ Melhores": são os carros com nota 7+ cujo lance atual ainda está barato.',
 '2) Em cada aba: Nota (cor) + Decisão rápida + Minha opinião. Lance BOM (verde), MÉDIO (amarelo) e MÁXIMO (laranja) mostram até onde ir.',
 '3) Durante a disputa, digite o lance atual na coluna H: a fase e a decisão mudam sozinhas.',
 '4) As contas (FIPE, 30%, OLX, custos) estão escondidas à direita: clique no "+" em cima das colunas para ver.',
 '5) Premissas (30% de desconto, 5% de comissão, limites das fases) ficam na aba "Premissas".']
for k, t in enumerate(avisos): RS.cell(endr + 4 + k, 1, t).font = norm
for j, w in enumerate([28, 17, 44, 16, 8, 11, 15, 14, 14, 62], 1): RS.column_dimensions[L(j)].width = w
RS.row_dimensions[4].height = 32

