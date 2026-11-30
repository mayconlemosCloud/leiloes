"""O que está escrito NA TELA do vídeo do leilão (regras puras sobre o texto lido pelo OCR) — O VÍDEO MANDA.
Layout da tela da Freitas (854x480): faixa de cima com "Lote / Lance Atual", caixa da fase ("DOU-LHE UMA"),
caixa do último lance e a linha com o nome do carro. As regiões ficam aqui; quem recorta e lê é o adaptador de OCR.
"""
import difflib, re

REGIOES = {'topo': (40, 58, 770, 95), 'fase': (650, 105, 810, 138), 'caixa': (575, 145, 810, 200), 'titulo': (45, 395, 810, 418)}
TAMANHO = (854, 480)
FASES = ('DOU-LHE UMA', 'DOU-LHE DUAS', 'HOMOLOGANDO', 'VENDIDO', 'CONDICIONAL', 'SEM LICITANTE', 'REPASSE', 'RETIRADO', 'EM PREG')

def valor(txt):
    m = re.findall(r'R\s?[$S5]\s?([\d.]+,\d\d)', txt or '')     # o OCR às vezes lê "R$" como "RS"
    return float(m[-1].replace('.', '').replace(',', '.')) if m else None

def normaliza_fase(f):
    f = re.sub(r'\s+', ' ', (f or '')).strip().upper()
    f = re.sub(r'DOU\s*-?\s*LHE\s*', 'DOU-LHE ', f)
    for chave in FASES:
        if chave in f: return 'EM PREGÃO' if chave == 'EM PREG' else chave
    return f

def interpretar(t):
    """textos das regiões -> {'lote','lance','inicial','fase','titulo','hora_lance'}."""
    topo = t.get('topo', '')
    m = re.search(r'lote\D{0,6}(\d{3})', topo, re.I) or re.match(r'\D{0,8}(\d{3})\b', topo)
    lote = int(m.group(1)) if m else None
    caixa = t.get('caixa') or ''
    inicial = None
    if re.search(r'inicial', caixa, re.I):      # "Confirme o Lance Inicial R$ 39.000": ninguém deu lance ainda
        inicial, lance = valor(caixa), None
    else:
        lance = valor(caixa) or valor(re.split(r'Incr', topo)[0]) or None     # "Lance Atual R$ 0,00" = sem lance
    hora = re.search(r'(\d\d:\d\d:\d\d)', caixa)
    return dict(lote=lote or None, lance=lance, inicial=inicial, fase=normaliza_fase(t.get('fase')), titulo=(t.get('titulo') or '').strip(),
                hora_lance=hora.group(1) if hora else None)

def _limpa(s):
    s = (s or '').upper().split(',')[0]
    return re.sub(r'[^A-Z0-9]', '', s.replace('O', '0').replace('I', '1'))

def lote_pelo_titulo(titulo, titulos):
    """carro escrito na tela -> nº do lote (só se o nome bater bem com UM lote)."""
    alvo = _limpa(titulo)
    if len(alvo) < 6: return None
    notas = sorted(((difflib.SequenceMatcher(None, alvo, _limpa(t)).ratio(), n) for n, t in titulos.items()), reverse=True)
    if notas and notas[0][0] >= 0.8 and (len(notas) == 1 or notas[0][0] - notas[1][0] >= 0.06): return notas[0][1]
    return None

def conferir(res, titulos):
    """o número lido precisa existir no leilão; sem número, tenta pelo nome do carro. Nunca chuta."""
    if res.get('erro') or not titulos: return res
    if res.get('lote') not in titulos:
        res['lote_lido'] = res.get('lote')
        res['lote'] = lote_pelo_titulo(res.get('titulo'), titulos)
        if res['lote']: res['pelo_titulo'] = True
    return res
