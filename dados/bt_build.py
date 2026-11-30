import json, os, re, sys, statistics as st
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import FormulaRule, ColorScaleRule
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.comments import Comment
import opiniao, chines

OUT = sys.argv[1]
LST = json.load(open(os.path.join(D, 'bt_8199.json'), encoding='utf-8'))
FP = json.load(open(os.path.join(D, 'bt_fipe.json'), encoding='utf-8'))

# mesmas regras da planilha principal
GRAVE = r'BIELA|QUEIMANDO|CABECOTE|AGUA NO CARTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|MOTOR DANIFICADO|BATENDO VALVULAS|SEM MOTOR'
ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|AMASSADO'
MEC = r'ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|ESCAPAMENTO|AIR BAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL|INJEÇÃO|GRANIZO|FERRUGEM|ENFERRUJADO'
LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'
def categoria(obs):
    o = obs.upper()
    for rx, c in ((GRAVE, 'Grave (motor)'), (ESTR, 'Estrutural'), (MEC, 'Mecânico/elétrico'), (LEVE, 'Leve')):
        if re.search(rx, o): return c
    return 'Bom'
PERFIL = {'limpo': 0.20, 'mec': 0.30, 'sin': 0.35, 'grave': 0.40}
CH = {'Alta': 0.05, 'Média': 0.02, 'Baixa': 0.0}; CH_RISCO = 0.03; COM = 0.05
SUV = r'COMPASS|PULSE|FASTBACK|TERA|KICKS|T-CROSS|T CROSS|NIVUS|TIGGO|XC40|XC 40|VELAR|CACTUS|TRACKER|CRETA|DUSTER|ECOSPORT|HR-V|RENEGADE|TUCSON|SPORTAGE|2008|3008|AIRCROSS|CAPTUR|TAOS|ASX|OUTLANDER|HAVAL|SONG|X1|Q3|Q5|YARIS CROSS|C ?CROSS|COROLLA CROSS'
PICK = r'TORO|RAMPAGE|RAM 3500|AMAROK|SAVEIRO|STRADA|HILUX|S10|RANGER|MONTANA|OROCH|L200|FRONTIER|TRITON'
UTIL = r'KANGOO|FIORINO|MASTER|SPRINTER|DOBLO|PARTNER|KGOO'
def tipo(n):
    u = n.upper()
    if re.search(PICK, u): return 'Caminhonete'
    if re.search(SUV, u): return 'SUV'
    if re.search(UTIL, u): return 'Utilitário'
    return 'Passeio'

def nome_bonito(r, f):
    if f and f.get('modelo'):
        m = opiniao.marca(r['tit']) or r['tit'].split('/')[0].title()
        return opiniao.nome_limpo({'veic': r['tit'], 'fmod': f['modelo']}, 'Freitas') or f"{m} {f['modelo']}"
    return re.sub(r'^I/', '', r['tit']).title()

rows = []
for r in LST:
    f = FP.get(str(r['lote'])) or {}
    st_full = r['status']; tag = ''
    for t in ('SUCATA', 'SINISTRO', 'REMARCADO'):
        if st_full.startswith(t): tag = t; st_full = st_full[len(t):].strip()
    obs = r.get('obs') or ''
    if tag == 'SUCATA': obs = ('SUCATA. ' + obs).strip()
    if tag == 'SINISTRO': obs = ('SINISTRO RECUPERADO. ' + obs).strip()
    cat = categoria(obs)
    if tag == 'SUCATA': cat = 'Grave (motor)'
    nome = nome_bonito(r, f)
    tp = tipo(nome + ' ' + r['tit'])
    ano_mod = int(r['ano'].split('/')[1])
    row = dict(lote=r['lote'], veic=r['tit'], ano=r['ano'], km=None, obs=obs or 'Nada declarado além do padrão (vendido no estado, mecânica sem teste)', cat=cat,
               lance=r['valor'], fipe=f.get('now'), fmod=f.get('modelo') or 'não encontrado', olx=None, olxn=0, desp=r.get('desp') or 2350, uf='SP',
               link=f"https://www.freitasleiloeiro.com.br/Leiloes/LoteDetalhes?leilaoId=8199&loteNumero={r['lote']}", motivo='')
    nota, txt, liq, dp = opiniao.avaliar(row, 'Freitas', nome)
    u = obs.upper()
    if cat in ('Grave (motor)', 'Estrutural'): perf, pn = 'grave', 'Defeito grave ou estrutural'
    elif 'SINISTRO' in u or 'BLIND' in u: perf, pn = 'sin', 'Sinistro recuperado ou blindado'
    elif cat == 'Mecânico/elétrico': perf, pn = 'mec', 'Defeito mecânico/elétrico'
    else: perf, pn = 'limpo', 'Carro limpo'
    exp = chines.exposicao(nome, tp); risk = 'Não'; q6 = None; ctxt = f'Exposição {exp} (análise completa dos chineses fica para depois)'
    desc = PERFIL[perf] + CH[exp] + (CH_RISCO if risk == 'Sim' else 0)
    fipe = f.get('now')
    if fipe:
        valor_leilao = fipe * (1 - desc)
        mx = max(0, (valor_leilao - row['desp']) / (1 + COM)); bom, med = mx * 0.70, mx * 0.85
        fin = r['valor']
        fase = 'Bom' if fin <= bom else 'Médio' if fin <= med else 'Apertado' if fin <= mx else 'Ultrapassado'
        pctf = fin / fipe
    else:
        valor_leilao = mx = bom = med = None; fase = 'Sem FIPE'; pctf = None
    status = st_full
    if fase == 'Sem FIPE': ver = '— sem FIPE'
    elif status == 'VENDIDO':
        ver = {'Bom': '✅ Saiu barato', 'Médio': '👍 Bom negócio', 'Apertado': '⚠️ No limite', 'Ultrapassado': '❌ Saiu caro'}[fase]
    elif status == 'CONDICIONAL':
        ver = {'Bom': '⏳ Lance barato (banco ainda decide)', 'Médio': '⏳ Lance bom (banco decide)', 'Apertado': '⏳ No limite (banco decide)', 'Ultrapassado': '❌ Lance acima do nosso máximo'}[fase]
    elif 'SEM LICITANTE' in status or 'BAIXA OFERTA' in status:
        ver = '🟦 Ninguém comprou' + (f' – abriu {fase.lower()} p/ nós' if fase else '')
    else:
        ver = '— ' + status.lower()
    rows.append(dict(row, nome=nome, tipo=tp, status=status, tag=tag, nota=nota, txt=txt, liq=liq, fase=fase, ver=ver, pctf=pctf, bom=bom, med=med, mx=mx,
                     vl=valor_leilao, desc=desc, perfn=pn, exp=exp, risk=risk, ctxt=ctxt, q6=q6, zero=f.get('zero_now'), inicial=r.get('lance_inicial'),
                     teve=r['teve_lance'], total=(r['valor'] * (1 + COM) + row['desp'])))

# ---------------- planilha ----------------
AR = 'Arial'; norm = Font(name=AR, size=10); bold = Font(name=AR, bold=True, size=10)
linkf = Font(name=AR, color='0563C1', underline='single', size=10); MONEY = '#,##0;(#,##0);-'
thin = Side(style='thin', color='D0D0D0'); BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal='center', vertical='center', wrap_text=True); vtop = Alignment(vertical='center', wrap_text=True)
wb = Workbook(); RS = wb.active; RS.title = 'Resumo do teste'
ws = wb.create_sheet('Leilão 27-11 encerrado')
H = [('A', 'Lote', 7), ('B', 'Carro', 32), ('C', 'Tipo', 11), ('D', 'Ano', 10), ('E', 'Resultado no leilão', 14), ('F', 'LANCE FINAL (R$)', 13),
     ('G', 'Lance final em % da FIPE', 10), ('H', 'Em que faixa nossa caiu', 13), ('I', 'Veredito do teste', 22), ('J', 'Nota (0 a 10)', 8), ('K', 'Minha opinião', 58),
     ('L', 'LANCE BOM (até R$)', 12), ('M', 'LANCE MÉDIO (até R$)', 12), ('N', 'LANCE MÁXIMO (até R$)', 13), ('O', 'FIPE nov/26 (R$)', 12), ('P', 'Modelo FIPE usado', 30),
     ('Q', 'Desconto aplicado', 9), ('R', 'Perfil', 16), ('S', 'Defeitos declarados', 42), ('T', '🇨🇳 Chineses e mercado', 52), ('U', 'Taxa do lote (R$)', 10),
     ('V', 'Total pago pelo arrematante (lance + 5% + taxa)', 14), ('W', 'Lance inicial (R$)', 12), ('X', 'Teve lance?', 8)]
GROUPS = [('A', 'D', 'O CARRO', '1F3864'), ('E', 'I', 'O QUE ACONTECEU x NOSSA REGRA', 'C00000'), ('J', 'K', 'MINHA ANÁLISE', '375623'),
          ('L', 'N', 'NOSSAS FAIXAS DE LANCE', '833C0B'), ('O', 'R', 'VALOR', '2F5597'), ('S', 'X', 'DETALHES', '404040')]
ws['A1'] = 'Teste da planilha num leilão JÁ ENCERRADO – Freitas, 27/11/2026 (veículos de passeio)'; ws['A1'].font = Font(name=AR, bold=True, size=14, color='1F3864')
ws['A2'] = '🔗 Página do leilão'; ws['A2'].hyperlink = 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8199'; ws['A2'].font = linkf
ws['E2'] = 'Mesmas regras da planilha principal: desconto por perfil (25/30/35/40%) + ajuste dos chineses, menos 5% de comissão e a taxa do lote. FIPE de novembro/2026 (site oficial). Sem frete/transferência.'
ws['E2'].font = Font(name=AR, italic=True, size=9, color='595959')
HR = 5
for a, b, t, cor in GROUPS:
    ws.merge_cells(f'{a}{HR-1}:{b}{HR-1}'); c = ws[f'{a}{HR-1}']; c.value = t; c.font = Font(name=AR, bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=cor); c.alignment = center
from openpyxl.utils import column_index_from_string as CI
for col, h, w in H:
    c = ws[f'{col}{HR}']; c.value = h; c.font = Font(name=AR, bold=True, color='FFFFFF', size=10); c.alignment = center
    c.fill = PatternFill('solid', fgColor=next(g[3] for g in GROUPS if CI(g[0]) <= CI(col) <= CI(g[1])))
    ws.column_dimensions[col].width = w
ws.row_dimensions[HR].height = 40
ORD = {'VENDIDO': 0, 'CONDICIONAL': 1}
rows.sort(key=lambda x: (ORD.get(x['status'], 2), -(x['nota'] or 0)))
for i, x in enumerate(rows, start=HR + 1):
    vals = {'A': x['lote'], 'B': x['nome'], 'C': x['tipo'], 'D': x['ano'], 'E': (x['tag'] + ' ' + x['status']).strip(), 'F': x['lance'], 'G': x['pctf'], 'H': x['fase'],
            'I': x['ver'], 'J': x['nota'], 'K': x['txt'], 'L': x['bom'], 'M': x['med'], 'N': x['mx'], 'O': x['fipe'], 'P': x['fmod'], 'Q': x['desc'], 'R': x['perfn'],
            'S': x['obs'], 'T': x['ctxt'], 'U': x['desp'], 'V': x['total'], 'W': x['inicial'], 'X': 'Sim' if x['teve'] else 'Não'}
    for col, v in vals.items():
        c = ws[f'{col}{i}']; c.value = v; c.border = BORDER; c.font = norm; c.alignment = vtop if col in 'BKSTP' else center
        if col in 'FLMNOUVW': c.number_format = MONEY
    ws[f'G{i}'].number_format = '0%'; ws[f'Q{i}'].number_format = '0%'; ws[f'J{i}'].number_format = '0.0'
    ws[f'A{i}'].hyperlink = x['link']; ws[f'A{i}'].font = linkf
    ws[f'B{i}'].font = Font(name=AR, bold=True, size=10); ws[f'F{i}'].font = Font(name=AR, bold=True, size=11, color='0000FF')
    for col, cor in (('L', 'E2EFDA'), ('M', 'FFF2CC'), ('N', 'FBE5D6')): ws[f'{col}{i}'].fill = PatternFill('solid', fgColor=cor)
    ws.row_dimensions[i].height = 60
last = HR + len(rows)
ws.freeze_panes = f'C{HR+1}'; ws.auto_filter.ref = f'A{HR}:X{last}'
for t, bg in (('✅', 'C6EFCE'), ('👍', 'E2EFDA'), ('⚠️', 'FFEB9C'), ('❌', 'FFC7CE'), ('⏳', 'FFF2CC'), ('🟦', 'DDEBF7')):
    ws.conditional_formatting.add(f'I{HR+1}:I{last}', FormulaRule(formula=[f'LEFT($I{HR+1},1)="{t[0]}"'], fill=PatternFill('solid', fgColor=bg)))
for t, bg in (('Bom', 'C6EFCE'), ('Médio', 'FFEB9C'), ('Apertado', 'F8CBAD'), ('Ultrapassado', 'FFC7CE')):
    ws.conditional_formatting.add(f'H{HR+1}:H{last}', FormulaRule(formula=[f'$H{HR+1}="{t}"'], fill=PatternFill('solid', fgColor=bg)))
ws.conditional_formatting.add(f'J{HR+1}:J{last}', ColorScaleRule(start_type='num', start_value=1, start_color='F8696B', mid_type='num', mid_value=5.5, mid_color='FFEB84', end_type='num', end_value=10, end_color='63BE7B'))

# ---------------- resumo ----------------
RS['A1'] = 'Teste da planilha num leilão que JÁ ACONTECEU – Freitas, 27/11/2026'; RS['A1'].font = Font(name=AR, bold=True, size=14, color='1F3864')
RS['A2'] = 'Pergunta: se eu tivesse usado a planilha nesse leilão, os carros saíram bons ou não? Lance final vs. nossas faixas (bom / médio / máximo).'; RS['A2'].font = Font(name=AR, italic=True)
def bloco(r0, titulo, subset):
    RS.cell(r0, 1, titulo).font = Font(name=AR, bold=True, size=12)
    cnt = {}
    for x in subset: cnt[x['fase']] = cnt.get(x['fase'], 0) + 1
    hdr = ['Faixa onde o lance final caiu', 'Carros', '% do grupo']
    for j, h in enumerate(hdr, 1):
        c = RS.cell(r0 + 1, j, h); c.font = Font(name=AR, bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F3864')
    n = sum(v for k, v in cnt.items() if k != 'Sem FIPE') or 1
    for k, (lab, cor) in enumerate((('Bom', 'C6EFCE'), ('Médio', 'FFEB9C'), ('Apertado', 'F8CBAD'), ('Ultrapassado', 'FFC7CE'), ('Sem FIPE', 'D9D9D9')), start=r0 + 2):
        RS.cell(k, 1, {'Bom': 'Bom (barato)', 'Médio': 'Médio (bom negócio)', 'Apertado': 'Apertado (no limite)', 'Ultrapassado': 'Passou do nosso máximo (caro)', 'Sem FIPE': 'Sem FIPE (não deu p/ avaliar)'}[lab]).fill = PatternFill('solid', fgColor=cor)
        RS.cell(k, 2, cnt.get(lab, 0)); c = RS.cell(k, 3, cnt.get(lab, 0) / n if lab != 'Sem FIPE' else None); c.number_format = '0%'
    return r0 + 8
vend = [x for x in rows if x['status'] == 'VENDIDO']; cond = [x for x in rows if x['status'] == 'CONDICIONAL']
r = bloco(4, f'1) Carros VENDIDOS ({len(vend)})', vend)
r = bloco(r, f'2) Carros CONDICIONAIS – lance dado, banco ainda decide ({len(cond)})', cond)
pv = [x['pctf'] for x in vend if x['pctf']]; pc = [x['pctf'] for x in cond if x['pctf']]
win = [x for x in vend if x['mx'] and x['mx'] >= x['lance']]
RS.cell(r, 1, 'Números-chave').font = Font(name=AR, bold=True, size=12)
lines = [f'Lance final dos VENDIDOS: mediana de {st.median(pv):.0%} da FIPE (de {min(pv):.0%} a {max(pv):.0%}).' if pv else '',
         f'Lance dos CONDICIONAIS: mediana de {st.median(pc):.0%} da FIPE.' if pc else '',
         f'Com o nosso LANCE MÁXIMO, eu teria arrematado {len(win)} dos {len([x for x in vend if x["mx"]])} carros vendidos (os que fecharam até o nosso teto).',
         f'Desses, {len([x for x in win if x["fase"] in ("Bom", "Médio")])} saíram na faixa BOM ou MÉDIA (bons negócios pela regra).',
         'Carros "Sem FIPE": a FIPE desses ainda não foi buscada (a consulta foi interrompida). Os números acima valem só para os carros com FIPE.']
for k, t in enumerate([l for l in lines if l], start=r + 1): RS.cell(k, 1, '• ' + t).font = norm
r = r + 8
RS.cell(r, 1, 'Melhores negócios que aconteceram (VENDIDOS na faixa Bom/Médio, nota 6+)').font = Font(name=AR, bold=True, size=12)
best = sorted([x for x in vend if x['fase'] in ('Bom', 'Médio') and x['nota'] >= 6], key=lambda x: x['pctf'] or 9)[:20]
hd = ['Lote', 'Carro', 'Ano', 'Lance final', '% FIPE', 'Nosso máximo', 'Nota', 'Defeitos']
for j, h in enumerate(hd, 1):
    c = RS.cell(r + 1, j, h); c.font = Font(name=AR, bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='375623')
for k, x in enumerate(best, start=r + 2):
    vals = [x['lote'], x['nome'], x['ano'], x['lance'], x['pctf'], x['mx'], x['nota'], x['obs'][:90]]
    for j, v in enumerate(vals, 1):
        c = RS.cell(k, j, v); c.font = norm
    RS.cell(k, 1).hyperlink = x['link']; RS.cell(k, 1).font = linkf
    RS.cell(k, 4).number_format = MONEY; RS.cell(k, 6).number_format = MONEY; RS.cell(k, 5).number_format = '0%'
for j, w in enumerate([34, 34, 10, 12, 9, 12, 7, 70], 1): RS.column_dimensions[L(j)].width = w
wb.save(OUT)
print('ok', len(rows), 'vendidos', len(vend), 'cond', len(cond), 'pv', st.median(pv) if pv else None, 'win', len(win))
import collections
print('vend fases', collections.Counter(x['fase'] for x in vend)); print('cond fases', collections.Counter(x['fase'] for x in cond))
