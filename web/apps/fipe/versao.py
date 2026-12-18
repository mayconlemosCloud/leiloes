"""QUAL VERSÃO DA FIPE É A DO LOTE (regra pura).
O título do leiloeiro muitas vezes só diz o modelo ("JEEP/RENEGADE") ou usa siglas ("T CROSS HL TSI AE").
- siglas viram palavras (HL = Highline, AE = automático…) e as abreviações da FIPE também (Hig. = Highline, Dies. = diesel…)
- dicas da página do lote (combustível, 4x4, câmbio) tiram as versões que não podem ser
- se ainda sobra mais de uma versão possível: VERSÃO INCERTA -> usa a MAIS BARATA (nunca um limite alto por chute)
  e avisa a faixa de FIPE, para a pessoa conferir nas fotos e trocar a versão.
"""
import re
from .nomes import modelo_do_titulo
from .nomes import tokens as _tokens

# siglas do título do leiloeiro (antes de virar palavras)
SIGLAS_TITULO = [(r'\bT CROSS\b', 'TCROSS'), (r'\bAE\b', 'AUT'), (r'\bA/T\b', 'AUT'), (r'\bTA\b', 'AUT'), (r'\bAUTOMATIC[OA]\b', 'AUT'),
                 (r'\bMANUAL\b', 'MEC'), (r'\bHIB(RIDO)?\b', 'HIBRIDO'), (r'\bTL\b', 'TRENDLINE'), (r'\bMB5\b', ' '), (r'\bAF5\b', ' ')]
# abreviações dos nomes da FIPE
SIGLAS_FIPE = {'HIG': 'HIGHLINE', 'HIGH': 'HIGHLINE', 'COMFOR': 'COMFORTLINE', 'COMF': 'COMFORTLINE', 'COMFORT': 'COMFORTLINE',
               'TREND': 'TRENDLINE', 'AUT': 'AUT', 'MEC': 'MEC', 'DIES': 'DIESEL', 'DIESEL': 'DIESEL', 'HIB': 'HIBRIDO', 'HIBRIDO': 'HIBRIDO',
               'HYBRID': 'HIBRIDO', 'ELETRICO': 'ELETRICO', 'ELET': 'ELETRICO', 'EV': 'ELETRICO', 'LIM': 'LIMITED', 'LTD': 'LIMITED',
               'LONGIT': 'LONGITUDE', 'SPORT': 'SPORT', 'TB': 'TURBO'}
GENERICOS = {'FLEX', 'TURBO', 'TB', 'AUT', 'MEC', '16V', '8V', '12V', '4P', '5P', '2P', 'GASOLINA', 'ALCOOL', 'MPI', 'TSI', 'T', 'MSI'}
COMBUSTIVEIS = ('DIESEL', 'HIBRIDO', 'ELETRICO')


def _norm(txt):
    return [SIGLAS_FIPE.get(t.strip('.()').upper(), t.strip('.()').upper()) for t in _tokens(txt) if t.strip('.()')]

def tokens_titulo(titulo):
    t = ' ' + modelo_do_titulo(titulo) + ' '
    for a, b in SIGLAS_TITULO: t = re.sub(a, b, t)
    return _norm(t)

def dicas(titulo, dica=''):
    """o que dá para saber sem a versão: câmbio, combustível, tração."""
    tk = set(tokens_titulo(titulo))
    d = ' ' + (dica or '').upper() + ' '
    comb = next((c for c in COMBUSTIVEIS if c in tk), None)
    if not comb:
        if re.search(r'COMBUST[IÍ]VEL:\s*DIESEL|\bDIESEL\b', d): comb = 'DIESEL'
        elif re.search(r'H[IÍ]BRIDO', d): comb = 'HIBRIDO'
        elif re.search(r'COMBUST[IÍ]VEL:\s*EL[EÉ]TRIC', d): comb = 'ELETRICO'
        elif re.search(r'COMBUST[IÍ]VEL:\s*FLEX', d): comb = 'FLEX'
        elif re.search(r'COMBUST[IÍ]VEL:\s*GASOLINA', d): comb = 'GASOLINA'
        elif re.search(r'COMBUST[IÍ]VEL:\s*([AÁ]LCOOL)', d): comb = 'COMUM'
    cambio = 'AUT' if 'AUT' in tk or re.search(r'C[AÂ]MBIO:\s*AUTOM', d) else ('MEC' if 'MEC' in tk or re.search(r'C[AÂ]MBIO:\s*MANUAL', d) else None)
    return dict(combustivel=comb, cambio=cambio, x4='4X4' in tk or bool(re.search(r'\b4X4\b', d)))

def _pode(op_tokens, h):
    """a versão FIPE é compatível com as dicas?"""
    s = set(op_tokens)
    c = h['combustivel']
    if c in COMBUSTIVEIS and c not in s: return False
    if c in (None, 'COMUM', 'FLEX', 'GASOLINA') and s & set(COMBUSTIVEIS): return False         # sem dica: nunca pega diesel/híbrido/elétrico (mais caros)
    if h['cambio'] == 'AUT' and 'MEC' in s: return False
    if h['cambio'] == 'MEC' and 'AUT' in s: return False
    if h['x4'] and not ({'4X4', 'AWD', '4WD'} & s): return False
    return True

def escolher(titulo, opcoes, dica=''):
    """opcoes = [{'modelo','valor','confere'}] (da FIPE). -> {'modelo','valor','incerta','faixa','n','motivo'} ou None."""
    ops = [o for o in opcoes if o.get('confere') and o.get('valor')]
    if not ops: return None
    h = dicas(titulo, dica)
    tk = tokens_titulo(titulo)
    nome = {tk[0]} if tk else set()                   # 1ª palavra = o modelo (RENEGADE, T-CROSS…)
    extras = [t for t in tk if t not in nome and t not in GENERICOS and not re.fullmatch(r'\d', t)]
    boas = [o for o in ops if _pode(_norm(o['modelo']), h)] or ops
    if h['combustivel'] == 'FLEX': boas = [o for o in boas if 'FLEX' in _norm(o['modelo'])] or boas          # flex: só as versões Flex
    if h['combustivel'] == 'GASOLINA': boas = [o for o in boas if 'FLEX' not in _norm(o['modelo'])] or boas  # gasolina: tira as Flex
    def pontos(o):
        lt = set(_norm(o['modelo']))
        return sum(1 for t in extras if t in lt)
    melhor = max(pontos(o) for o in boas)
    if extras and melhor > 0:
        topo = [o for o in boas if pontos(o) == melhor]
        if len(topo) == 1:
            o = topo[0]
            return dict(modelo=o['modelo'], valor=o['valor'], incerta=False, faixa=None, n=1, motivo='versão do título')
        boas = topo                                    # empate: continua incerta, só entre as que casam o título
    o = min(boas, key=lambda x: x['valor'])
    vs = [x['valor'] for x in boas]
    if len(boas) == 1:
        return dict(modelo=o['modelo'], valor=o['valor'], incerta=False, faixa=None, n=1, motivo='única versão possível')
    return dict(modelo=o['modelo'], valor=o['valor'], incerta=True, faixa=(min(vs), max(vs)), n=len(boas), motivo='o título não diz a versão')

def aviso(e):
    """texto do aviso de versão incerta (aparece nos alertas do lote)."""
    if not e or not e.get('incerta'): return None
    a, b = e['faixa']
    return (f'versão incerta: o título não diz a versão — usei a mais barata de {e["n"]} possíveis '
            f'(FIPE de R$ {a:,.0f} a R$ {b:,.0f}); confira nas fotos e troque a versão').replace(',', '.')
