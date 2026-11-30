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
