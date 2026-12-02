"""Preço de mercado pelos anúncios (OLX) — regra pura: dos anúncios lidos na busca, fica só o mesmo modelo e ano,
de preferência o mesmo motor; tira valores absurdos; a referência é a MEDIANA (não a média, que um anúncio exagerado puxa)."""
import re, statistics

def _tokens(s):
    return [t for t in re.split(r'[^a-z0-9.]+', (s or '').lower()) if t]

def _motor(s):
    m = re.search(r'(?<![\d.])([1-6]\.\d)(?!\d)', s or '')
    return m.group(1) if m else None

LEILAO = re.compile(r'leil[ãa]o|sinistr|recuperad[oa]|monta|remarcad|batid', re.I)

def de_leilao(titulo):
    """anúncio que se declara carro de leilão/sinistro (revende mais barato)."""
    return bool(LEILAO.search(titulo or ''))

def resumo_olx(anuncios, carro, ano_modelo, link=None, so_leilao=False):
    """anuncios: [{titulo, preco, km, link, detalhes}] -> {olx_mediana, olx_n, olx_exemplo, olx_link} ou None.
    so_leilao=False: anúncios comuns (fora os de leilão) · True: só os que dizem ser de leilão/sinistro."""
    modelo = [t for t in _tokens(carro) if not re.fullmatch(r'\d+(\.\d+)?v?|flex|aut\.?|mec\.?|turbo|tsi|\d+p\.?', t)][:1]
    ano = str(ano_modelo or '')[-4:]
    motor = _motor(carro)
    bons = []
    for a in anuncios or []:
        p, t = a.get('preco') or 0, (a.get('titulo') or '').lower()
        if p < 3000: continue                                        # "R$ 0", parcela, consórcio
        if de_leilao(a.get('titulo')) != so_leilao: continue
        if ano and ano not in t: continue                            # ano do modelo no título
        if modelo and modelo[0] not in t: continue
        bons.append(dict(a, motor=_motor(t) or _motor(a.get('detalhes', ''))))
    mesmo_motor = [a for a in bons if motor and a['motor'] == motor]
    if len(mesmo_motor) >= 3: bons = mesmo_motor
    if not bons: return None
    med = statistics.median(a['preco'] for a in bons)
    bons = [a for a in bons if 0.5 * med <= a['preco'] <= 1.8 * med]    # fora: anúncio de peça, erro de digitação
    if not bons: return None
    med = statistics.median(a['preco'] for a in bons)
    ex = min(bons, key=lambda a: abs(a['preco'] - med))
    km = f" · {ex['km']:,.0f} km".replace(',', '.') if ex.get('km') else ''
    return dict(olx_mediana=round(med), olx_n=len(bons), olx_exemplo=f"R$ {ex['preco']:,.0f}".replace(',', '.') + km + f" · {ex.get('titulo', '')[:60]}",
                olx_link=ex.get('link') or link)
