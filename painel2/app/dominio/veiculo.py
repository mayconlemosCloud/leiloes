"""Regras sobre o veículo do lote (puras): tipo (carro/moto/caminhão) e se a versão FIPE confere com o título do site."""
import re

MOTO = re.compile(r'^(I/|IMP/)?(HONDA|YAMAHA|SUZUKI|KAWASAKI|DAFRA|SHINERAY|TRIUMPH|HARLEY|HARLEY-DAVIDSON|BMW|KTM|DUCATI|ROYAL ENFIELD|ROYAL|HAOJUE|BULL|MOTTU|AVELLOZ)/'
                  r'(CG|ADV|BIZ|POP|CB|CBR|XRE|PCX|NXR|ELITE|NC|XR|FAZER|FACTOR|YBR|NMAX|XMAX|MT|LANDER|CROSSER|BURGMAN|GSX|V-STROM|NINJA|Z\d|R\d|G \d|F \d|'
                  r'S \d|TIGER|STREET|FLUO|NEO|SH|CRF|TENERE|XTZ|DK|NH|DR|JET|WORKER|SPEED|DUKE|SCRAMBLER|METEOR|HUNTER|CLASSIC|ENFIELD|NX)', re.I)
CAMINHAO = re.compile(r'^(I/|IMP/)?(SCANIA|IVECO|VOLVO/(FH|FM|VM|NH)|M\.? ?BENZ/(ATEGO|ACCELO|AXOR|ACTROS|L ?\d|LS|ATRON|\d)|MB/(ATEGO|ACCELO|AXOR|ACTROS)|'
                      r'SR/|REB/|VW/(\d{1,2}[.\d]*|CONSTELLATION|DELIVERY|WORKER|METEOR)|FORD/CARGO|INTERNATIONAL|DAF/|FOTON/|AGRALE/|JAC/T\d|HYUNDAI/HD)', re.I)

def tipo_veiculo(titulo):
    t = (titulo or '').upper().strip()
    if MOTO.match(t): return 'moto'
    if CAMINHAO.match(t): return 'caminhao'
    return 'carro'

def ano_modelo(ano):
    """'2021/2022' -> 2022 (None se não der para ler)."""
    try: return int(str(ano).split('/')[-1])
    except (TypeError, ValueError): return None

def modelo_do_titulo(titulo):
    """'I/FORD FUSION TITGTDIFWD' -> 'FUSION TITGTDIFWD' · 'VW/NOVO FOX' -> 'NOVO FOX'."""
    t = re.sub(r'^(I|IMP)/', '', (titulo or '').upper()).strip()
    cab = t.split(' ', 1)[0]
    if '/' in cab: return t.split('/', 1)[1]
    return t.split(' ', 1)[1] if ' ' in t else t          # 'FORD FUSION ...': tira a marca

def _tokens(txt):
    # abreviações da FIPE (regra pura, mantida junto do casamento de modelos em dados/bt_fipe.py)
    from bt_fipe import tokens
    return tokens(txt)

def cilindradas(txt):
    return set(re.findall(r'(?<![\d.])([1-6]\.\d)(?![\d])', ' '.join(_tokens(txt))))

def modelo_confere(titulo, modelo_fipe):
    """o nome do modelo do título precisa aparecer no modelo FIPE (evita ADV 160 -> HR-V, FOX -> Gol)
    e, se os dois dizem o motor, o motor tem que ser o mesmo (Q3 2.0 -> RS Q3 2.5 não confere)."""
    if not modelo_fipe: return False
    tok = [x for x in re.split(r'[^A-Z0-9]+', modelo_do_titulo(titulo)) if len(x) >= 2 and x not in ('NOVO', 'NOVA', 'NEW', 'GRAND')]
    if tok:
        alvo = re.split(r'[^A-Z0-9]+', modelo_fipe.upper())
        junto = re.sub(r'[^A-Z0-9]', '', modelo_fipe.upper())
        nome_ok = any(a == tok[0] or (len(tok[0]) >= 4 and a.startswith(tok[0])) or (len(a) >= 4 and tok[0].startswith(a)) for a in alvo) \
            or (len(tok[0]) >= 3 and tok[0] in junto)
        if not nome_ok: return False
    ct, cf = cilindradas(modelo_do_titulo(titulo)), cilindradas(modelo_fipe)
    return not (ct and cf and not (ct & cf))
