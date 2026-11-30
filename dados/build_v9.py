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
GRAVE = r'BIELA|QUEIMANDO|CABECOTE|AGUA NO CARTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|MOTOR DANIFICADO|BATENDO VALVULAS'
ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|AMASSADO'
MEC = r'ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|ESCAPAMENTO|AIR BAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL|INJEÇÃO|GRANIZO|FERRUGEM|ENFERRUJADO'
LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'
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
    fp = dict(VIP_FIPE[str(lote)])
    if lote == 113: fp = {'valor': 'R$ 48.386,00', 'modelo': 'VERSA UNIQUE 1.6 16V Flex 4p Mec.'}; obs = obs.replace('. FIPE usou a versão SV 1.6 (aproximada)', '')
    vip_rows[ev].append(dict(lote=lote, veic=veic, ano=ano, km=km or None, patio=f'{pat}/SP', obs=f'{proc}. {obs}', cat=cat,
        lance=lance, tem_lance='Sim' if nl else 'Não', fipe=pv(fp['valor']), fmod=fp['modelo'].encode('latin-1', 'ignore').decode('latin-1').replace('\ufffd', 'i'),
        olx=om, olxn=on, fator=fat, motivo=mot, desp=1900, uf='SP', func=func, link='https://www.vipleiloes.com.br/evento/anuncio/' + slug))
for k in ('seg', 'fin', 'con'):
    SHEETS.append((VIP_EV[k], sorted(vip_rows[k], key=lambda x: x['lote'])))

FR_EV = {
 8204: ('Freitas 30-11 Bradesco', 'Freitas Leiloeiro', 'Exclusivo Bradesco (Sta. Bárbara)', '30/11/2026 10:00', 'Sérgio Villa Nova de Freitas', 'Online e presencial', 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8204', "Santa Bárbara d'Oeste/SP"),
 8208: ('Freitas 01-12 Utinga', 'Freitas Leiloeiro', 'Financeiras (Utinga)', '01/12/2026 10:00', 'Sérgio Villa Nova de Freitas', 'Online e presencial', 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8208', 'Santo André (Utinga)/SP'),
 8209: ('Freitas 02-12 Sta Barbara', 'Freitas Leiloeiro', 'Financeiras (Sta. Bárbara)', '02/12/2026 10:00', 'Sérgio Villa Nova de Freitas', 'Online e presencial', 'https://www.freitasleiloeiro.com.br/Leiloes/Lotes?leilaoId=8209', "Santa Bárbara d'Oeste/SP"),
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
 ('Desconto – Carro limpo', 0.25, '0%', 'Financiamento ou locadora, sem defeito sério. Para USO PRÓPRIO: o documento não fica marcado como leilão.'),
 ('Desconto – Defeito mecânico/elétrico', 0.3, '0%', 'Arrefecimento, correia, airbag, injeção, ferrugem, elétrica etc.'),
 ('Desconto – Sinistro recuperado ou blindado', 0.35, '0%', 'Sinistro fica no histórico; seguro e revenda mais difíceis.'),
 ('Desconto – Defeito grave ou estrutural', 0.4, '0%', 'Motor (biela, cabeçote, alagamento) ou dano estrutural: a conta não inclui o conserto, a margem vem do desconto.'),
 ('Mín. de anúncios na OLX p/ usar a OLX', 10, '0', 'Abaixo disso usa só a FIPE como mercado'),
 ('Comissão do leiloeiro', 0.05, '0.0%', 'VIP, Freitas e Sodré: 5% sobre o lance. Já é descontada do lance máximo.'),
 ('Outros custos administrativos por carro (R$)', 0, '#,##0', 'Opcional: documentação, despachante etc. Põe aqui se quiser que também saia do lance máximo. Começa em 0.'),
 ('Fase BOM: lance até X% do lance máximo', 0.70, '0%', 'Até aqui o lance é bom: sobra bastante margem.'),
 ('Fase MÉDIO: lance até X% do lance máximo', 0.85, '0%', 'Entre o bom e este limite o lance é médio. Acima disso, até o lance máximo, é apertado.'),
 ('Referência: lance de venda típico na Freitas (% da FIPE)', 0.57, '0%', 'Mediana dos 26 carros VENDIDOS na Freitas de 24 a 27/11/2026 (inteiros, 2017+).'),
 ('Chineses – ajuste extra exposição ALTA', 0.05, '0%', 'SUVs, híbridos/elétricos e sedãs médios: onde BYD, GWM, Chery, GAC e Leapmotor mais derrubam preço. Somado ao desconto do perfil.'),
 ('Chineses – ajuste extra exposição MÉDIA', 0.02, '0%', 'Picapes médias e compactos turbo/sedãs: efeito indireto.'),
 ('Chineses – ajuste extra exposição BAIXA', 0.00, '0%', 'Carros de entrada e picapes pequenas: chineses quase não brigam aqui.'),
 ('Chineses – extra se o modelo JÁ está caindo', 0.03, '0%', 'Quando a FIPE caiu 5%+ em 6 meses, o 0 km baixou 4%+, ou o usado vale 88%+ do 0 km.'),
]
for i, (lab, val, fmt, nt) in enumerate(prem, start=3):
    P.cell(i, 1, lab).font = norm; c = P.cell(i, 2, val); c.font = blue; c.fill = yellow; c.number_format = fmt
    P.cell(i, 3, nt).font = Font(name=AR, italic=True, color='595959', size=10)
# B3 desvalorização, B4 min OLX, B5 comissão, B6 outros custos
P['A18'] = 'Como o lance máximo é calculado'; P['A18'].font = bold
notes = ['FIPE = 100% (valor do carro que NÃO é de leilão). Cada carro recebe um desconto conforme o perfil (linhas 3 a 6): carro limpo 25%, defeito mecânico 30%, sinistro/blindado 35%, defeito grave/estrutural 40%.',
 'FIPE menos o desconto = valor do carro de leilão (o máximo que você quer gastar no total). Para mudar o desconto de UM carro, abra as colunas escondidas (+) e troque a coluna AK.',
 'Custos do leilão = taxa do lote (operacional/pátio/logística, escrita na ficha) + 5% de comissão + outros custos (aba Premissas).',
 'LANCE MÁXIMO = o lance que, somado aos custos do leilão, dá exatamente "FIPE menos o desconto". Ex.: valor de leilão = 50 mil e custos = 10 mil -> lance máximo = 40 mil.',
 'CARROS CHINESES: cada carro recebe um ajuste extra (linhas 13 a 16) somado ao desconto do perfil, conforme a exposição do segmento aos chineses e se a FIPE/0 km já está caindo. Para desligar, ponha 0%.',
 'Frete, transferência e reparo NÃO entram. A coluna "OLX menos desconto" é só para comparar. Sem FIPE, usa a mediana da OLX.',
 'Fases do lance: BOM = até 70% do lance máximo; MÉDIO = até 85%; APERTADO = até 100% (o lance máximo); ULTRAPASSADO = acima do máximo, não vale a pena.',
 'Lance atual = valor do lote em 29/11/2026. Sobe durante a disputa.',
 'Atenção: o defeito declarado (coluna "Estado / defeitos") não entra na conta. Carro com motor batendo ou dano estrutural vale menos do que a conta mostra.']
for i, t in enumerate(notes, start=19): P.cell(i, 1, t).font = norm
P['A29'] = 'Fontes'; P['A29'].font = bold
fontes = ['Lotes: sites oficiais vipleiloes.com.br, freitasleiloeiro.com.br e sodresantoro.com.br, coletados em 29/11/2026.',
 'Taxas do leilão: Freitas e Sodré = valor escrito na ficha de cada lote (depósito/operacional + logística). VIP = R$ 1.900, exemplo do edital (confira no edital).',
 'FIPE: tabela FIPE novembro/2026 (API pública parallelum.com.br/fipe). A coluna "Modelo FIPE usado" mostra a versão comparada.',
 'OLX: mediana dos preços ANUNCIADOS em SP (1ª página, até 50 anúncios), mesmo modelo e ano, em 29/11/2026. É preço pedido, não vendido.',
 'Freitas: abas mostram só carros "inteiros" (sem sinistro) de 2018 em diante. Sodré: só lotes "sem sinistro" de 2016 em diante.']
for i, t in enumerate(fontes, start=30): P.cell(i, 1, t).font = norm
P.column_dimensions['A'].width = 44; P.column_dimensions['B'].width = 10; P.column_dimensions['C'].width = 100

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
        ('W', 'Desconto de leilão (R$)'), ('X', 'FIPE menos desconto = valor de leilão (R$)'), ('Y', 'OLX menos desconto (R$)'), ('Z', 'Taxa do lote (R$)'), ('AA', 'Outros custos adm. (R$)'),
        ('AB', 'Comissão 5% (R$)'), ('AC', 'Custos do leilão (R$)'), ('AD', 'Total gasto no lance máx. (R$)'), ('AE', 'Folga até o máximo (R$)'), ('AF', 'Gravidade do defeito'),
        ('AG', 'Lance bom (nº)'), ('AH', 'Lance médio (nº)'), ('AI', 'Lance máximo (nº)'), ('AJ', 'Nº anúncios OLX'), ('AK', 'Desconto total do carro (%) – pode editar'), ('AL', 'Perfil de desconto'),
        ('AM', '🇨🇳 Carros chineses e mercado (FIPE 6 meses, 0 km)'), ('AN', 'Exposição aos chineses'), ('AO', 'Já está caindo?'), ('AP', 'Ajuste chineses (%)')]
WID = {'A': 7, 'B': 34, 'C': 12, 'D': 10, 'E': 9, 'F': 20, 'G': 8, 'H': 17, 'I': 60, 'J': 12, 'K': 13, 'L': 34, 'M': 34, 'N': 38,
       'O': 12, 'P': 14, 'Q': 22, 'R': 28, 'S': 9, 'T': 45, 'U': 14, 'V': 18}
GROUPS = [('A', 'F', 'O CARRO', '1F3864'), ('G', 'I', 'MINHA ANÁLISE', '375623'), ('J', 'N', 'LANCES', '833C0B'),
          ('O', 'R', 'VALOR DO CARRO (confira)', '2F5597'), ('S', 'V', 'O QUE SABER', '404040'),
          ('W', 'AE', 'DE ONDE VEM A CONTA  (clique no + acima para abrir)', '7F7F7F'), ('AF', 'AF', 'DEFEITO', '404040'), ('AG', 'AL', 'NÚMEROS E DESCONTO DO CARRO', '7F7F7F'), ('AM', 'AM', 'CARROS CHINESES', 'C00000'), ('AN', 'AP', 'AJUSTE CHINÊS', '7F7F7F')]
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
import chines
TREND = _json.load(open(os.path.join(D, 'fipe_trend.json'), encoding='utf-8'))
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
        put('L', f'=IF(X{i}=0,"sem referência","R$ "&FIXED(AG{i},0)&CHAR(10)&"✔ BOM: no final de tudo você paga R$ "&FIXED((AG{i}*(1+Premissas!$B$8)+Z{i}+AA{i}),0)&" (lance + 5% de comissão + taxa do leilão) = "&FIXED((AG{i}*(1+Premissas!$B$8)+Z{i}+AA{i})/(X{i}/(1-AK{i}))*100,0)&"% da FIPE. Sobram R$ "&FIXED(X{i}-(AG{i}*(1+Premissas!$B$8)+Z{i}+AA{i}),0)&" de folga até o valor de carro de leilão (FIPE − "&FIXED(AK{i}*100,0)&"%).")', Font(name=AR, bold=True, size=9, color='006100'), None, vtop, PatternFill('solid', fgColor='E2EFDA'))
        put('M', f'=IF(X{i}=0,"sem referência","R$ "&FIXED(AH{i},0)&CHAR(10)&"≈ MÉDIO: no final de tudo você paga R$ "&FIXED((AH{i}*(1+Premissas!$B$8)+Z{i}+AA{i}),0)&" (lance + 5% + taxa) = "&FIXED((AH{i}*(1+Premissas!$B$8)+Z{i}+AA{i})/(X{i}/(1-AK{i}))*100,0)&"% da FIPE. Ainda abaixo do valor de carro de leilão, sobram R$ "&FIXED(X{i}-(AH{i}*(1+Premissas!$B$8)+Z{i}+AA{i}),0)&".")', Font(name=AR, bold=True, size=9, color='7F6000'), None, vtop, PatternFill('solid', fgColor='FFF2CC'))
        put('N', f'=IF(X{i}=0,"sem referência","R$ "&FIXED(AI{i},0)&CHAR(10)&"⛔ TETO: no final de tudo você paga R$ "&FIXED((AI{i}*(1+Premissas!$B$8)+Z{i}+AA{i}),0)&" (lance + 5% + taxa) = FIPE − "&FIXED(AK{i}*100,0)&"% ("&MID(AL{i},12,40)&IF(AP{i}>0," + "&FIXED(AP{i}*100,0)&"% por causa dos chineses","")&"). Acima disso você paga mais do que um carro de leilão vale. Na Freitas os carros fecharam em ~"&FIXED(Premissas!$B$12*100,0)&"% da FIPE (R$ "&FIXED((X{i}/(1-AK{i}))*Premissas!$B$12,0)&" de lance).")', Font(name=AR, bold=True, size=9, color='833C0B'), None, vtop, PatternFill('solid', fgColor='FBE5D6'))
        put('AG', f'=AI{i}*Premissas!$B$10', fmt=MONEY)
        put('AH', f'=AI{i}*Premissas!$B$11', fmt=MONEY)
        put('AI', f'=MAX(0,(X{i}-Z{i}-AA{i})/(1+Premissas!$B$8))', fmt=MONEY)
        put('AJ', r['olxn'], blue)
        _u = (r['obs'] or '').upper()
        if r['cat'] in ('Grave (motor)', 'Estrutural') or 'MOTOR FALTANDO' in _u: _perf = 'Desconto – Defeito grave ou estrutural'
        elif 'SINISTRO RECUPERADO' in _u or 'BLIND' in _u or 'BLIND' in nome.upper(): _perf = 'Desconto – Sinistro recuperado ou blindado'
        elif r['cat'] == 'Mecânico/elétrico': _perf = 'Desconto – Defeito mecânico/elétrico'
        else: _perf = 'Desconto – Carro limpo'
        c = put('AK', f'=IFERROR(INDEX(Premissas!$B$3:$B$6,MATCH(AL{i},Premissas!$A$3:$A$6,0)),Premissas!$B$4)+AP{i}', Font(name=AR, bold=True, color='0000FF'), '0%', center, PatternFill('solid', fgColor='FFFF00'))
        put('AL', _perf, Font(name=AR, size=9))
        _tk = ('V' + str(r['lote'])) if 'vipleiloes' in r['link'] else (('F' + '-'.join(_re.search(r'leilaoId=(\d+)&loteNumero=(\d+)', r['link']).groups())) if 'freitas' in r['link'] else ('S' + '-'.join(_re.search(r'leilao/(\d+)/lote/(\d+)', r['link']).groups())))
        _exp, _risk, _txt, _q6 = chines.analisar(nome, tipo(nome), int(str(r['ano']).split('/')[-1]), TREND.get(_tk))
        c = put('AM', _txt, Font(name=AR, size=9, color='7F0000'))
        if _risk == 'Sim': c.fill = PatternFill('solid', fgColor='FCE4D6')
        put('AN', _exp, al=center)
        put('AO', _risk, al=center)
        put('AP', f'=IF(AN{i}="Alta",Premissas!$B$13,IF(AN{i}="Média",Premissas!$B$14,Premissas!$B$15))+IF(AO{i}="Sim",Premissas!$B$16,0)', fmt='0%', al=center)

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
        put('W', f'=IF(ISNUMBER(O{i}),O{i},IF(AND(ISNUMBER(P{i}),AJ{i}>=Premissas!$B$7),P{i},0))*AK{i}', fmt=MONEY)
        put('X', f'=IF(ISNUMBER(O{i}),O{i},IF(AND(ISNUMBER(P{i}),AJ{i}>=Premissas!$B$7),P{i},0))-W{i}', fmt=MONEY)
        put('Y', f'=IF(P{i}="","",P{i}*(1-AK{i}))', fmt=MONEY)
        put('Z', r['desp'], blue, MONEY)
        put('AA', '=Premissas!$B$9', fmt=MONEY)
        put('AB', f'=AI{i}*Premissas!$B$8', fmt=MONEY)
        put('AC', f'=Z{i}+AA{i}+AB{i}', fmt=MONEY)
        put('AD', f'=AI{i}+AC{i}', fmt=MONEY)
        put('AE', f'=AI{i}-J{i}', fmt=MONEY)
        put('AF', r['cat'])
        ws.row_dimensions[i].height = 105
    last = HR + len(allrows)
    for colL, _ in COLS: ws.column_dimensions[colL].width = WID.get(colL, 12)
    ws.column_dimensions.group('W', 'AE', hidden=True, outline_level=1)
    ws.column_dimensions['AF'].width = 16
    ws.column_dimensions.group('AG', 'AL', hidden=True, outline_level=1)
    ws.column_dimensions['AM'].width = 60
    ws.column_dimensions.group('AN', 'AP', hidden=True, outline_level=1)
    ws.freeze_panes = f'C{HR+1}'
    ws.auto_filter.ref = f'A{HR}:AP{last}'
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
    ws.cell(HR, CI('N')).comment = Comment('Lance máximo = (FIPE menos o desconto do carro) menos os custos do leilão (taxa do lote + 5% de comissão). Desconto = perfil (limpo 25%, mecânico 30%, sinistro/blindado 35%, grave/estrutural 40%) + ajuste dos chineses (0 a 8%). Tudo na aba Premissas.', 'Análise')
    ws.cell(HR, CI('L')).comment = Comment('BOM = 70% do lance máximo. Embaixo: quanto você paga no final de tudo (lance + 5% de comissão + taxa do leilão), quanto isso é da FIPE e a folga.', 'Análise')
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
 '5) As contas (FIPE, desconto, OLX, custos) estão escondidas à direita: clique no "+" em cima das colunas para ver. O desconto de cada carro fica na coluna AK (amarela).',
 '6) Desconto por perfil (uso próprio): carro limpo 25%, defeito mecânico 30%, sinistro/blindado 35%, grave/estrutural 40%. Muda na aba "Premissas".',
 '',
 'REFERÊNCIA REAL (Freitas, leilões de 24 a 27/11/2026, carros inteiros 2017+ comparados com a FIPE):',
 '   • 26 carros VENDIDOS: o lance final ficou em média (mediana) em 57% da FIPE (de 31% a 71%); 5 dos 26 passaram do nosso lance máximo.',
 '   • 54 carros CONDICIONAIS (banco ainda não aceitou): lance mediano de 52% da FIPE.',
 '   • Ou seja: nosso lance máximo (de ~54% a ~68% da FIPE, conforme o perfil) fica perto ou ACIMA do preço em que os carros costumam fechar. Na Freitas o lance INICIAL já começa perto disso porque o banco define o mínimo.']
for k, t in enumerate(avisos): RS.cell(endr + 4 + k, 1, t).font = norm
for j, w in enumerate([10, 30, 8, 7, 12, 9, 10, 11, 15, 14, 14, 10, 62], 1): RS.column_dimensions[L(j)].width = w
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
print('ok', [(s[0], s[5]) for s in summary])
