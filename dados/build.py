import json, os, re, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.hyperlink import Hyperlink

D = os.path.dirname(os.path.abspath(__file__))
OLD = r'C:\Users\mayco\AppData\Local\Temp\claude\18df32d36e4a227c\ae8f38c5-1426-48f5-aa42-e7772d9dfb8e\scratchpad'
OUT = sys.argv[1]

# ---------- dados ----------
src = open(os.path.join(OLD, 'scripts', 'build_xlsx.py'), encoding='utf-8').read().split("AR = 'Arial'")[0]
src = src.replace("here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))", f"here = r'{OLD}'")
ns = {}; exec(src, ns)
VIP_R = ns['R']; VIP_FIPE = ns['fipe']
fr = json.load(open(os.path.join(D, 'freitas.json'), encoding='utf-8'))
so = json.load(open(os.path.join(D, 'sodre.json'), encoding='utf-8'))
fipe_new = json.load(open(os.path.join(D, 'fipe_new.json'), encoding='utf-8'))
olx = json.load(open(os.path.join(D, 'olx_results.json'), encoding='utf-8'))
sys.path.insert(0, D)
from olx_q import q_for

def pv(s): return float(s.replace('R$', '').replace('.', '').replace(',', '.').strip())

# ---------- categoria de estado ----------
GRAVE = r'BIELA|QUEIMANDO|CABECOTE|AGUA NO CARTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|INJEÇÃO DANIFICADO|MOTOR DANIFICADO|BATENDO VALVULAS'
ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|GRANIZO|AMASSADO'
MEC = r'ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|ESCAPAMENTO|AIR BAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL'
LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|FERRUGEM|ENFERRUJADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'
CAT_FATOR = {'Bom': 0.95, 'Leve': 0.93, 'Mecânico/elétrico': 0.90, 'Estrutural': 0.80, 'Grave (motor)': 0.70}

def categoria(obs):
    o = obs.upper()
    if re.search(GRAVE, o): return 'Grave (motor)'
    if re.search(ESTR, o): return 'Estrutural'
    if re.search(MEC, o): return 'Mecânico/elétrico'
    if re.search(LEVE, o): return 'Leve'
    return 'Bom'

def km_fator(km, ano):
    if not km: return 1.0, ''
    idade = max(1, 2026 - ano + 1)
    pa = km / idade
    if km >= 200000 or pa >= 40000: return 0.80, f'km muito alto ({km:,.0f})'.replace(',', '.')
    if km >= 150000 or pa >= 28000: return 0.85, f'km alto ({km:,.0f})'.replace(',', '.')
    if km >= 110000 or pa >= 20000: return 0.90, f'km acima da média ({km:,.0f})'.replace(',', '.')
    return 1.0, ''

def olx_for(title, y):
    q, m = q_for(title)
    r = olx.get(f'{q} {y}', {})
    return r.get('med'), r.get('n', 0)

# ---------- montar linhas por aba ----------
SHEETS = []  # (nome_aba, info, rows)

VIP_EV = {
 'seg': ('VIP 30-11 10h Seguradoras', 'VIP Leilões', 'Seguradoras (lotes da Localiza e Bradesco)', '30/11/2026 10:00', 'Vicente Paulo', 'Online', 'https://www.vipleiloes.com.br/evento/detalhes/301126bspa'),
 'fin': ('VIP 30-11 14h Financeiras', 'VIP Leilões', 'Financeiras (Itaú, Bradesco, particulares)', '30/11/2026 14:00', 'Vicente Paulo', 'Online', 'https://www.vipleiloes.com.br/evento/detalhes/301126bssc'),
 'con': ('VIP 30-11 9h Conservado', 'VIP Leilões', 'Conservado (só a RAM 3500)', '30/11/2026 09:00', 'Erico Sobral', 'Eletrônico', 'https://www.vipleiloes.com.br/evento/detalhes/301126tdmar'),
}
SEG = {204,207,208,212,214,217,218,221,222,228,229,230,236,237,241,302}
vip_rows = {'seg': [], 'fin': [], 'con': []}
for r in VIP_R:
    (lote, veic, ano, km, func, proc, pat, com, obs, lance, nl, hora, om, on, fat, mot, slug) = r
    ev = 'seg' if lote in SEG else ('con' if lote == 100 else 'fin')
    cat = 'Ligou na entrada' if func == 'Sim' else 'Não ligou / sem info'
    fp = VIP_FIPE[str(lote)]
    vip_rows[ev].append(dict(lote=lote, veic=veic, ano=ano, km=km or None, patio=f'{pat}/SP', obs=f'{proc}. {obs}', cat=cat,
        lance=lance, tem_lance='Sim' if nl else 'Não', fipe=pv(fp['valor']), fmod=fp['modelo'].encode('latin-1', 'ignore').decode('latin-1').replace('\ufffd', 'i'),
        olx=om, olxn=on, fator=fat, motivo=mot, desp=1900, uf='SP', link='https://www.vipleiloes.com.br/evento/anuncio/' + slug))
for k in ('seg', 'fin', 'con'):
    SHEETS.append((VIP_EV[k], sorted(vip_rows[k], key=lambda x: x['lote'])))

FR_EV = {
 8204: ('Freitas 30-11 Bradesco', 'Freitas Leiloeiro', 'Leilão exclusivo de veículos Banco Bradesco', '30/11/2026 10:00', 'Sérgio Villa Nova de Freitas', 'Online e presencial', 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8204', "Santa Bárbara d'Oeste/SP"),
 8208: ('Freitas 01-12 Utinga', 'Freitas Leiloeiro', 'Veículos, motos, seminovos (financeiras)', '01/12/2026 10:00', 'Sérgio Villa Nova de Freitas', 'Online e presencial', 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8208', 'Santo André (Utinga)/SP'),
 8209: ('Freitas 02-12 Sta Barbara', 'Freitas Leiloeiro', 'Veículos de financeiras', '02/12/2026 10:00', 'Sérgio Villa Nova de Freitas', 'Online e presencial', 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8209', "Santa Bárbara d'Oeste/SP"),
}
fr_rows = {8204: [], 8208: [], 8209: []}
for (aid, lote, tit, ano, val, lb, dep, logi, obs) in fr:
    y = int(ano.split('/')[1]); cat = categoria(obs)
    f = fipe_new.get(f'F{aid}-{lote}', {})
    om, on = olx_for(tit, y)
    fat = CAT_FATOR[cat]
    extra = ''
    if 'BLINDADO' in obs.upper(): fat = round(fat * 0.85, 2); extra = '; blindado sem certificado: revenda difícil'
    if 'VELAR' in tit.upper(): fat = 0.5; extra = '; motor e câmbio desmontados em carro importado: reparo pode passar de R$ 50 mil'
    mot = {'Bom': 'Sem defeito declarado, mas mecânica sem teste', 'Leve': 'Defeito leve declarado', 'Mecânico/elétrico': 'Defeito mecânico/elétrico declarado',
           'Estrutural': 'Dano estrutural declarado: derruba a revenda', 'Grave (motor)': 'Motor/alagamento: risco alto de reparo caro'}[cat] + extra
    nome = tit.split('/', 1)[-1].strip().title() if '/' in tit else tit.title()
    fr_rows[aid].append(dict(lote=lote, veic=re.sub(r'^I/', '', tit), ano=ano, km=None, patio=FR_EV[aid][7], obs=obs or 'Nada declarado além do padrão (vendido no estado, mecânica sem teste)',
        cat=cat, lance=val, tem_lance='Sim' if lb else 'Não', fipe=f.get('valor'), fmod=f.get('modelo', 'não encontrado'), olx=om, olxn=on,
        fator=fat, motivo=mot, desp=dep + logi, uf='SP', link=f'https://www.freitasleiloeiro.com.br/Leiloes/LoteDetalhes?leilaoId={aid}&loteNumero={lote}'))
for k in (8204, 8208, 8209):
    SHEETS.append((FR_EV[k][:7], fr_rows[k]))

SO_EV = {
 29249: ('Sodre 30-11 9h30 Banco-Seg', 'Sodré Santoro', 'Banco, seguradoras etc. (só lotes sem sinistro)', '30/11/2026 09:30', 'Luiz Fernando de Abreu Sodré Santoro', 'Online', 'https://www.sodresantoro.com.br/veiculos/lotes'),
 29319: ('Sodre 30-11 16h Bradesco', 'Sodré Santoro', 'Grupo Bradesco (só lotes sem sinistro)', '30/11/2026 16:00', 'Luiz Fernando de Abreu Sodré Santoro', 'Online', 'https://www.sodresantoro.com.br/veiculos/lotes'),
 29314: ('Sodre 01-12 9h30 Banco-Seg', 'Sodré Santoro', 'Banco, seguradoras etc. (só lotes sem sinistro)', '01/12/2026 09:30', 'Luiz Fernando de Abreu Sodré Santoro', 'Online', 'https://www.sodresantoro.com.br/veiculos/lotes'),
}
so_rows = {29249: [], 29319: [], 29314: []}
for x in so:
    y = int(x['y'].split('/')[1]); cat = categoria(x['obs'])
    f = fipe_new.get(f"S{x['a']}-{x['lid']}", {})
    om, on = olx_for(x['t'], y)
    kf, kmot = km_fator(x['km'], y)
    fat = round(CAT_FATOR[cat] * kf, 2)
    mot = '; '.join([s for s in [{'Bom': 'Sem defeito declarado', 'Leve': 'Defeito leve declarado', 'Mecânico/elétrico': 'Defeito mecânico declarado', 'Estrutural': 'Dano estrutural', 'Grave (motor)': 'Motor danificado'}[cat], kmot,
          'blindado: revenda mais difícil' if 'blind' in x['t'].lower() else ''] if s])
    if 'blind' in x['t'].lower(): fat = round(fat * 0.85, 2)
    uf = 'PR' if '/PR' in x['loc'] else 'SP'
    so_rows[x['a']].append(dict(lote=x['n'], veic=x['t'], ano=x['y'], km=x['km'], patio=x['loc'], obs=f"{x['cli']}. {x['obs']}", cat=cat,
        lance=x['v'], tem_lance='Sim' if x['lb'] else 'Não', fipe=f.get('valor'), fmod=f.get('modelo', 'não encontrado na FIPE'), olx=om, olxn=on,
        fator=fat, motivo=mot, desp=x['dep'] + x['log'], uf=uf, link=f"https://leilao.sodresantoro.com.br/leilao/{x['a']}/lote/{x['lid']}/"))
for k in (29249, 29319, 29314):
    SHEETS.append((SO_EV[k], so_rows[k]))

# ---------- estilos ----------
AR = 'Arial'
norm = Font(name=AR, size=10); bold = Font(name=AR, bold=True, size=10); blue = Font(name=AR, color='0000FF', size=10)
hf = Font(name=AR, bold=True, color='FFFFFF', size=10); hdr = PatternFill('solid', fgColor='1F3864')
yellow = PatternFill('solid', fgColor='FFFF00'); linkf = Font(name=AR, color='0563C1', underline='single', size=10)
MONEY = '#,##0;(#,##0);-'
wrap = Alignment(wrap_text=True, vertical='top')

wb = Workbook()
# ---------- Resumo (preenchido depois) ----------
RS = wb.active; RS.title = 'Resumo'

# ---------- Premissas ----------
P = wb.create_sheet('Premissas')
P['A1'] = 'Premissas (edite só as células amarelas; todas as abas recalculam)'; P['A1'].font = Font(name=AR, bold=True, size=13)
prem = [
 ('Desvalorização por ser carro de leilão', 0.30, '0%', 'O carro de leilão vale ~30% menos que um igual do mercado. O lance máximo é o mercado menos esse desconto.'),
 ('Mín. de anúncios na OLX p/ usar a OLX', 10, '0', 'Abaixo disso usa só a FIPE como mercado'),
 ('Comissão do leiloeiro', 0.05, '0.0%', 'VIP, Freitas e Sodré: 5% sobre o lance. Já é descontada do lance máximo.'),
 ('Outros custos administrativos por carro (R$)', 0, '#,##0', 'Opcional: documentação, despachante etc. Põe aqui se quiser que também saia do lance máximo. Começa em 0.'),
 ('Fase BOM: lance até X% do lance máximo', 0.70, '0%', 'Até aqui o lance é bom: sobra bastante margem.'),
 ('Fase MÉDIO: lance até X% do lance máximo', 0.85, '0%', 'Entre o bom e este limite o lance é médio. Acima disso, até o lance máximo, é apertado.'),
]
for i, (lab, val, fmt, nt) in enumerate(prem, start=3):
    P.cell(i, 1, lab).font = norm; c = P.cell(i, 2, val); c.font = blue; c.fill = yellow; c.number_format = fmt
    P.cell(i, 3, nt).font = Font(name=AR, italic=True, color='595959', size=10)
# B3 desvalorização, B4 min OLX, B5 comissão, B6 outros custos
P['A10'] = 'Como o lance máximo é calculado'; P['A10'].font = bold
notes = ['FIPE = 100% (valor do carro que NÃO é de leilão). "30% a menos" = 30% da FIPE. "FIPE - 30%" = valor do carro de leilão (o máximo que você quer gastar no total).',
 'Custos do leilão = taxa do lote (operacional/pátio/logística, escrita na ficha) + 5% de comissão + outros custos (aba Premissas).',
 'LANCE MÁXIMO = o lance que, somado aos custos do leilão, dá exatamente o valor "FIPE - 30%". Ex.: FIPE-30% = 50 mil e custos = 10 mil -> lance máximo = 40 mil.',
 'Frete e reparo NÃO entram. A coluna "OLX - 30%" é só para comparar. Sem FIPE, usa a mediana da OLX.',
 'Fases do lance: BOM = até 70% do lance máximo; MÉDIO = até 85%; APERTADO = até 100% (o lance máximo); ULTRAPASSADO = acima do máximo, não vale a pena.',
 'Lance atual = valor do lote em 29/11/2026. Sobe durante a disputa.',
 'Atenção: o defeito declarado (coluna "Estado / defeitos") não entra na conta. Carro com motor batendo ou dano estrutural vale menos do que a conta mostra.']
for i, t in enumerate(notes, start=11): P.cell(i, 1, t).font = norm
P['A19'] = 'Fontes'; P['A19'].font = bold
fontes = ['Lotes: sites oficiais vipleiloes.com.br, freitasleiloeiro.com.br e sodresantoro.com.br, coletados em 29/11/2026.',
 'Taxas do leilão: Freitas e Sodré = valor escrito na ficha de cada lote (depósito/operacional + logística). VIP = R$ 1.900, exemplo do edital (confira no edital).',
 'FIPE: tabela FIPE novembro/2026 (API pública parallelum.com.br/fipe). A coluna "Modelo FIPE usado" mostra a versão comparada.',
 'OLX: mediana dos preços ANUNCIADOS em SP (1ª página, até 50 anúncios), mesmo modelo e ano, em 29/11/2026. É preço pedido, não vendido.',
 'Freitas: abas mostram só carros "inteiros" (sem sinistro) de 2018 em diante. Sodré: só lotes "sem sinistro" de 2016 em diante.']
for i, t in enumerate(fontes, start=20): P.cell(i, 1, t).font = norm
P.column_dimensions['A'].width = 44; P.column_dimensions['B'].width = 10; P.column_dimensions['C'].width = 100

# ---------- abas de leilão ----------
H = ['Lote', 'Veículo', 'Ano', 'KM', 'Pátio', 'Estado / defeitos declarados', 'Gravidade do defeito', 'Lance atual (R$)', 'Já tem lance?',
     'FIPE (R$) = 100%', 'Modelo FIPE usado', '30% a menos (R$)', 'FIPE - 30% = valor do carro de leilão (R$)', 'OLX mediana (R$)', 'Nº anúncios OLX',
     'OLX - 30% (comparação) (R$)', 'Taxa do lote (R$)', 'Outros custos adm. (R$)', 'Comissão 5% (R$)', 'Custos do leilão (R$)',
     'LANCE BOM (até R$)', 'LANCE MÉDIO (até R$)', 'LANCE APERTADO = MÁXIMO (até R$)', 'Total que você gasta no máximo (R$)', 'Folga até o lance máximo (R$)',
     'Fase do lance atual', 'Link do lote']
W = [7, 30, 10, 9, 20, 48, 15, 12, 8, 12, 30, 12, 15, 11, 8, 13, 11, 10, 11, 12, 13, 13, 15, 13, 12, 15, 60]
g = PatternFill('solid', fgColor='C6EFCE'); yl = PatternFill('solid', fgColor='FFEB9C'); rd = PatternFill('solid', fgColor='FFC7CE'); gr = PatternFill('solid', fgColor='D9D9D9')
summary = []
for (info, rows) in SHEETS:
    name, leil, desc, dt, leiloeiro, modal, evlink = info
    ws = wb.create_sheet(name)
    ws['A1'] = f'{leil} – {desc}'; ws['A1'].font = Font(name=AR, bold=True, size=13)
    ws['A2'] = f'Data: {dt}   |   Leiloeiro: {leiloeiro}   |   Modalidade: {modal}'; ws['A2'].font = norm
    ws['A3'] = 'Página do leilão: '; ws['A3'].font = bold
    c = ws['B3']; c.value = evlink; c.hyperlink = evlink; c.font = linkf
    ws['F3'] = '← Voltar ao Resumo'; ws['F3'].hyperlink = Hyperlink(ref='F3', location="'Resumo'!A1"); ws['F3'].font = linkf
    HR = 5
    for j, h in enumerate(H, 1):
        c = ws.cell(HR, j, h); c.font = hf; c.fill = hdr; c.alignment = Alignment(wrap_text=True, vertical='center')
    ws.row_dimensions[HR].height = 42
    for i, r in enumerate(rows, start=HR + 1):
        vals = [r['lote'], r['veic'], r['ano'], r['km'], r['patio'], r['obs'], r['cat'], r['lance'], r['tem_lance'], r['fipe'], r['fmod']]
        for j, v in enumerate(vals, 1):
            c = ws.cell(i, j, v); c.font = blue if j in (8, 10) else norm
            if j == 6: c.alignment = wrap
        c = ws.cell(i, 14, r['olx']); c.font = blue
        c = ws.cell(i, 15, r['olxn']); c.font = blue
        lc = ws.cell(i, 1); lc.hyperlink = r['link']; lc.font = linkf
        # base = FIPE; se não houver FIPE, usa OLX
        ws.cell(i, 12, f'=IF(J{i}="",IF(N{i}="",0,N{i}),J{i})*Premissas!$B$3')
        ws.cell(i, 13, f'=IF(J{i}="",IF(N{i}="",0,N{i}),J{i})-L{i}')
        ws.cell(i, 16, f'=IF(N{i}="","",N{i}*(1-Premissas!$B$3))')
        c = ws.cell(i, 17, r['desp']); c.font = blue
        ws.cell(i, 18, '=Premissas!$B$6')
        ws.cell(i, 19, f'=W{i}*Premissas!$B$5')
        ws.cell(i, 20, f'=Q{i}+R{i}+S{i}')
        ws.cell(i, 21, f'=W{i}*Premissas!$B$7')
        ws.cell(i, 22, f'=W{i}*Premissas!$B$8')
        ws.cell(i, 23, f'=MAX(0,(M{i}-Q{i}-R{i})/(1+Premissas!$B$5))')
        ws.cell(i, 24, f'=W{i}+T{i}')
        ws.cell(i, 25, f'=W{i}-H{i}')
        ws.cell(i, 26, f'=IF(M{i}=0,"Sem referência",IF(H{i}<=U{i},"Bom",IF(H{i}<=V{i},"Médio",IF(H{i}<=W{i},"Apertado","Ultrapassado"))))')
        c = ws.cell(i, 27, r['link']); c.hyperlink = r['link']; c.font = linkf
        for j in (12, 13, 16, 18, 19, 20, 24, 25, 26): ws.cell(i, j).font = norm
        for j, cor in ((21, 'C6EFCE'), (22, 'FFEB9C'), (23, 'F8CBAD')):
            ws.cell(i, j).font = Font(name=AR, bold=True, size=10); ws.cell(i, j).fill = PatternFill('solid', fgColor=cor)
        for j in (8, 10, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25): ws.cell(i, j).number_format = MONEY
        ws.cell(i, 4).number_format = '#,##0'
    last = HR + len(rows)
    for j, w in enumerate(W, 1): ws.column_dimensions[L(j)].width = w
    ws.freeze_panes = ws.cell(HR + 1, 3)
    ws.auto_filter.ref = f'A{HR}:{L(len(H))}{last}'
    rng = f'Z{HR+1}:Z{last}'
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'$Z{HR+1}="Bom"'], fill=g))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'$Z{HR+1}="Médio"'], fill=yl))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'$Z{HR+1}="Apertado"'], fill=PatternFill('solid', fgColor='F8CBAD')))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'$Z{HR+1}="Ultrapassado"'], fill=rd))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'$Z{HR+1}="Sem referência"'], fill=gr))
    ws.conditional_formatting.add(f'G{HR+1}:G{last}', FormulaRule(formula=[f'$G{HR+1}="Grave (motor)"'], fill=rd))
    ws.conditional_formatting.add(f'G{HR+1}:G{last}', FormulaRule(formula=[f'$G{HR+1}="Estrutural"'], fill=yl))
    ws.cell(HR, 12).comment = Comment('30% da FIPE: quanto o carro perde por ser de leilão. Se não houver FIPE, usa a OLX.', 'Análise')
    ws.cell(HR, 13).comment = Comment('FIPE (100%) menos 30% = valor do carro de leilão = o máximo que você quer gastar no total.', 'Análise')
    ws.cell(HR, 23).comment = Comment('Lance máximo = valor do carro de leilão menos os custos do leilão (taxa do lote + 5% de comissão + outros custos). Lance + custos = FIPE - 30%.', 'Análise')
    ws.cell(HR, 21).comment = Comment('Até este lance a compra é BOA (70% do lance máximo; muda na aba Premissas).', 'Análise')
    ws.cell(HR, 22).comment = Comment('Até este lance a compra é MÉDIA (85% do lance máximo; muda na aba Premissas).', 'Análise')
    ws.cell(HR, 24).comment = Comment('Lance máximo + custos do leilão. Dá igual a "FIPE - 30%".', 'Análise')
    ws.cell(HR, 26).comment = Comment('Fase do lance atual: Bom, Médio, Apertado ou Ultrapassado (não vale a pena).', 'Análise')
    ws.cell(HR, 14).comment = Comment('Mediana de até 50 anúncios na OLX/SP, mesmo modelo e ano. Preço pedido, não vendido.', 'Análise')
    ws.cell(HR, 16).comment = Comment('Só para comparar: a mediana da OLX menos 30%.', 'Análise')
    summary.append((name, leil, desc, dt, leiloeiro, evlink, HR + 1, last, len(rows)))

# ---------- Resumo ----------
RS['A1'] = 'Leilões de carros de banco/financeira – SP e PR (coletado em 29/11/2026)'; RS['A1'].font = Font(name=AR, bold=True, size=14)
RS['A2'] = 'Clique no nome da aba para abrir. Lance máximo = (FIPE - 30%) menos os custos do leilão (taxa do lote + 5% de comissão). Os 30% e os custos podem ser mudados na aba "Premissas".'
RS['A2'].font = Font(name=AR, italic=True, size=10)
HH = ['Aba', 'Leiloeiro', 'Leilão', 'Data / hora', 'Leiloeiro oficial', 'Carros na aba', 'Lance atual BOM', 'MÉDIO', 'APERTADO', 'ULTRAPASSADO', 'Página do leilão']
for j, h in enumerate(HH, 1):
    c = RS.cell(4, j, h); c.font = hf; c.fill = hdr; c.alignment = Alignment(wrap_text=True, vertical='center')
for i, (name, leil, desc, dt, leiloeiro, evlink, r0, r1, n) in enumerate(summary, start=5):
    c = RS.cell(i, 1, name); c.hyperlink = Hyperlink(ref=f'A{i}', location=f"'{name}'!A1"); c.font = linkf
    for j, v in enumerate([leil, desc, dt, leiloeiro, n], 2): RS.cell(i, j, v).font = norm
    for j, lab in zip((7, 8, 9, 10), ('Bom', 'Médio', 'Apertado', 'Ultrapassado')):
        RS.cell(i, j, f"=COUNTIF('{name}'!$Z${r0}:$Z${r1},\"{lab}\")").font = norm
    c = RS.cell(i, 11, evlink); c.hyperlink = evlink; c.font = linkf
endr = 4 + len(summary)
RS.cell(endr + 1, 1, 'Total').font = bold
for j in (6, 7, 8, 9, 10):
    RS.cell(endr + 1, j, f'=SUM({L(j)}5:{L(j)}{endr})').font = bold
RS.cell(endr + 3, 1, 'Atenção').font = bold
avisos = ['Fases: BOM = até 70% do lance máximo; MÉDIO = até 85%; APERTADO = até o lance máximo; ULTRAPASSADO = passou do máximo, deixe o carro. O lance atual vai subir na disputa.',
 'O defeito declarado pelo leiloeiro não entra na conta. Veja a coluna "Gravidade do defeito": vermelho = motor/alagamento, amarelo = dano estrutural.',
 'Sodré: no momento quase todo o estoque é de seguradora (sinistro). Só entraram os lotes "sem sinistro".']
for k, t in enumerate(avisos): RS.cell(endr + 4 + k, 1, '• ' + t).font = norm
for j, w in enumerate([28, 17, 44, 16, 32, 9, 10, 9, 10, 13, 62], 1): RS.column_dimensions[L(j)].width = w
RS.row_dimensions[4].height = 30

# ---------- Colunas extras ----------
S = wb.create_sheet('Colunas extras')
S.append(['Coluna sugerida', 'Por que ajuda'])
for c in S[1]: c.font = hf; c.fill = hdr
for row in [('Lance final de lotes parecidos','Quanto carros iguais fecharam em leilões passados: melhor jeito de prever até onde a disputa vai'),
 ('Data da visitação','Ver o carro de perto evita surpresa'), ('Nota da vistoria (0 a 10)','O que você viu: lataria, pneus, interior, vazamentos'),
 ('Débitos (IPVA, multas, licenciamento)','Alguns lotes vêm com débito por conta do arrematante'), ('Prazo para receber o documento','Freitas avisa 30 a 50 dias úteis em vários lotes: carro parado custa'),
 ('Restrições (judicial, roubo/furto, sinistro)','Derrubam a revenda e às vezes impedem a transferência'), ('Custo do seguro','Carro de leilão pode ter seguro mais caro ou recusado'),
 ('Liquidez (dias para vender)','Onix, HB20, Kwid e Mobi vendem rápido; blindados e marcas pequenas demoram'), ('Lucro estimado na revenda (R$ e %)','Se o objetivo for revender'),
 ('Prioridade (1, 2, 3)','Decidir em qual lote focar quando vários disputam no mesmo horário'), ('Lance que você deu / resultado','Para aprender quanto os carros realmente fecham')]:
    S.append(list(row))
for r in S.iter_rows(min_row=2):
    for c in r: c.font = norm; c.alignment = Alignment(wrap_text=True)
S.column_dimensions['A'].width = 42; S.column_dimensions['B'].width = 90

wb.active = 0
from openpyxl.workbook.properties import CalcProperties
wb.calculation = CalcProperties(fullCalcOnLoad=True)
wb.save(OUT)
print('ok', [(s[0], s[8]) for s in summary])
