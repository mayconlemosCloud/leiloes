import re

ALTA = r'COMPASS|PULSE|FASTBACK|TERA|NIVUS|T-CROSS|KICKS|CACTUS|XC 40|XC40|VELAR|TIGGO|COROLLA|FUSION|ELANTRA|KANGOO|HYBRID|HÍBRID|ELÉTRIC|E-TECH|SENTRA|CIVIC|RENEGADE|TRACKER|CRETA|HR-V|DUSTER'
MEDIA = r'RAMPAGE|TORO|AMAROK|RAM 3500|S10|RANGER|HILUX|TURBO|TSI|T270|VIRTUS|CRONOS|ARGO TREKKING|SPIN|COBALT|ARRIZO|208|ETIOS|POLO COMFORT|HB20S|VERSA'
CONCORRENTES = {
    'Alta': 'concorre direto com BYD (Dolphin, Song, King), GWM (Haval H6), Chery/Omoda, GAC e Leapmotor, que chegaram com preço agressivo e muita tecnologia',
    'Média': 'sofre efeito indireto dos chineses (BYD Shark/GWM Poer nas picapes; Dolphin Mini e King puxando o preço dos compactos e sedãs)',
    'Baixa': 'segmento de entrada: os chineses quase não brigam aqui ainda; o preço do usado tende a segurar melhor',
}

def exposicao(nome, tipo):
    u = nome.upper()
    if re.search(ALTA, u) or tipo == 'SUV': return 'Alta'
    if re.search(MEDIA, u) or tipo == 'Caminhonete': return 'Média'
    return 'Baixa'

def pct(a, b):
    return (a / b - 1) * 100 if a and b else None

def fmt(v):
    return f'R$ {v:,.0f}'.replace(',', '.')

def analisar(nome, tipo, ano_mod, t):
    """t = {'now','old','zero_now','zero_old'}; devolve (exposicao, risco 'Sim'/'Não', texto, queda6m)"""
    exp = exposicao(nome, tipo)
    partes = [f'Exposição {exp.upper()}: ' + CONCORRENTES[exp] + '.']
    risco = False
    q6 = pct((t or {}).get('now'), (t or {}).get('old'))
    if q6 is not None:
        if q6 <= -1:
            partes.append(f'FIPE deste carro caiu {abs(q6):.1f}% em 6 meses (de {fmt(t["old"])} para {fmt(t["now"])}).')
        elif q6 >= 1:
            partes.append(f'FIPE deste carro subiu {q6:.1f}% em 6 meses ({fmt(t["old"])} → {fmt(t["now"])}).')
        else:
            partes.append('FIPE estável nos últimos 6 meses.')
        if q6 <= -5: risco = True
    zn, zo = (t or {}).get('zero_now'), (t or {}).get('zero_old')
    if zn:
        qz = pct(zn, zo)
        s = f'0 km hoje: {fmt(zn)}'
        if qz is not None and abs(qz) >= 1:
            s += f' ({"caiu" if qz < 0 else "subiu"} {abs(qz):.1f}% desde maio, era {fmt(zo)})'
        partes.append(s + '.')
        if qz is not None and qz <= -4: risco = True
        if t.get('now') and 2026 - ano_mod <= 2:
            r = t['now'] / zn * 100
            partes.append(f'Este usado vale {r:.0f}% do 0 km.')
            if r >= 88: risco = True; partes.append('Usado quase no preço do novo: com a montadora baixando o 0 km, o usado tende a cair.')
    else:
        partes.append('Modelo/versão não é mais vendido 0 km (fora de linha): a revenda depende só do mercado de usados.')
    if risco:
        partes.append('⚠ RISCO DE QUEDA: aplico desconto extra.')
    import re as _r
    txt = ' '.join(partes).replace('.0%', ',0%')
    for _d in '0123456789':
        for _e in '0123456789':
            txt = txt.replace(_d + '.' + _e + '%', _d + ',' + _e + '%')
    return exp, ('Sim' if risco else 'Não'), txt, q6
