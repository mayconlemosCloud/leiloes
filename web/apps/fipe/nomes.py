"""Regras puras de NOME do veículo (sem rede): título do leiloeiro x modelo da FIPE.
Mesmas regras do painel (dados/bt_fipe.py e app/dominio/veiculo.py)."""
import re
import unicodedata

# sigla da marca no título -> nome da marca na FIPE
MARCAS = {'CHEV': 'GM - CHEVROLET', 'CHEVROLET': 'GM - CHEVROLET', 'GM': 'GM - CHEVROLET', 'VW': 'VW - VOLKSWAGEN', 'FIAT': 'FIAT', 'FORD': 'FORD',
          'RENAULT': 'RENAULT', 'HYUNDAI': 'HYUNDAI', 'NISSAN': 'NISSAN', 'TOYOTA': 'TOYOTA', 'JEEP': 'JEEP', 'CITROEN': 'CITROEN', 'PEUGEOT': 'PEUGEOT',
          'HONDA': 'HONDA', 'CHERY': 'CAOA CHERY/CHERY', 'CAOACHERY': 'CAOA CHERY', 'MMC': 'MITSUBISHI', 'KIA': 'KIA MOTORS', 'BMW': 'BMW', 'AUDI': 'AUDI',
          'VOLVO': 'VOLVO', 'LR': 'LAND ROVER', 'RAM': 'RAM', 'BYD': 'BYD', 'GWM': 'GWM', 'JAC': 'JAC', 'SUZUKI': 'SUZUKI', 'MERCEDES': 'MERCEDES-BENZ',
          'M.BENZ': 'MERCEDES-BENZ', 'LIFAN': 'LIFAN', 'DODGE': 'DODGE', 'LEXUS': 'LEXUS', 'MINI': 'MINI', 'SSANGYONG': 'SSANGYONG', 'PORSCHE': 'PORSCHE',
          'SUBARU': 'SUBARU', 'CHRYSLER': 'CHRYSLER', 'JAGUAR': 'JAGUAR'}

# abreviações dos leiloeiros e da FIPE -> palavras comuns
ABREV = [(r'\b10TAT\b', ' 1.0 TB AUT '), (r'\b10TMT\b', ' 1.0 TB MEC '), (r'\b10MT\b', ' 1.0 MEC '), (r'\b1\.0MT\b', ' 1.0 MEC '), (r'\b10M\b', ' 1.0 MEC '),
         (r'\b1\.0M\b', ' 1.0 MEC '), (r'\b16A\b', ' 1.6 AUT '), (r'\b1\.6A\b', ' 1.6 AUT '), (r'\b18A\b', ' 1.8 AUT '), (r'\b16\b', ' 1.6 '), (r'\b14\b', ' 1.4 '),
         (r'\b18\b', ' 1.8 '), (r'\b20\b', ' 2.0 '), (r'\b10\b', ' 1.0 '), (r'\b15\b', ' 1.5 '), (r'\b13\b', ' 1.3 '), (r'\bAT\d?\b', ' AUT '), (r'\bMT\b', ' MEC '),
         (r'\bJOYE\b', ' JOY '), (r'\bLT[12]\b', ' LT '), (r'\bSEDITION\b', ' S EDITION '), (r'\bEXPR\b', ' EXPRESSION '), (r'\bAUTH\b', ' AUTHENTIQUE '),
         (r'\bLONG\b', ' LONGITUDE '), (r'\bTF\b', ' T270 '), (r'\bCL\b', ' COMFORTLINE '), (r'\bHL\b', ' HIGHLINE '), (r'\bAD\b', ' AUT '),
         (r'\bINTENS\b', ' INTENSE '), (r'\bCOMFOR\b', ' COMFORT '), (r'\bCVT\b', ' AUT '), (r'\bSD\b', ' SEDAN '), (r'\bHA\b', ' '), (r'C4CACTUS', 'C4 CACTUS'),
         (r'HB20S', ' HB20S '), (r'\bTIT2AT\b', ' TITANIUM AUT '), (r'\bMPI\b', ' 1.0 '), (r'\bTCROSS\b', ' T-CROSS '), (r'\bUX250H\b', ' UX 250H ')]

MOTO = re.compile(r'^(I/|IMP/)?(HONDA|YAMAHA|SUZUKI|KAWASAKI|DAFRA|SHINERAY|TRIUMPH|HARLEY|HARLEY-DAVIDSON|BMW|KTM|DUCATI|ROYAL ENFIELD|ROYAL|HAOJUE|BULL|MOTTU|AVELLOZ)/'
                  r'(CG|ADV|BIZ|POP|CB|CBR|XRE|PCX|NXR|ELITE|NC|XR|FAZER|FACTOR|YBR|NMAX|XMAX|MT|LANDER|CROSSER|BURGMAN|GSX|V-STROM|NINJA|Z\d|R\d|G \d|F \d|'
                  r'S \d|TIGER|STREET|FLUO|NEO|SH|CRF|TENERE|XTZ|DK|NH|DR|JET|WORKER|SPEED|DUKE|SCRAMBLER|METEOR|HUNTER|CLASSIC|ENFIELD|NX)', re.I)
CAMINHAO = re.compile(r'^(I/|IMP/)?(SCANIA|IVECO|VOLVO/(FH|FM|VM|NH)|M\.? ?BENZ/(ATEGO|ACCELO|AXOR|ACTROS|L ?\d|LS|ATRON|\d)|MB/(ATEGO|ACCELO|AXOR|ACTROS)|'
                      r'SR/|REB/|VW/(\d{1,2}[.\d]*|CONSTELLATION|DELIVERY|WORKER|METEOR)|FORD/CARGO|INTERNATIONAL|DAF/|FOTON/|AGRALE/|JAC/T\d|HYUNDAI/HD)', re.I)


def norm(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()


def tokens(s):
    s = ' ' + norm(s) + ' '
    for a, b in ABREV:
        s = re.sub(a, b, s)
    return [t for t in re.split(r'[\s/]+', s) if t]


def tipo_veiculo(titulo):
    t = (titulo or '').upper().strip()
    if MOTO.match(t):
        return 'moto'
    if CAMINHAO.match(t):
        return 'caminhao'
    return 'carro'


def ano_modelo(ano):
    """'2021/2022' -> 2022 (None se não der para ler)."""
    try:
        return int(str(ano).split('/')[-1])
    except (TypeError, ValueError):
        return None


def marca_e_resto(titulo, marcas_fipe):
    """'CHEV/ONIX PLUS 10TAT' + {nome FIPE: código} -> (código da marca, 'ONIX PLUS 10TAT'). Marca desconhecida: (None, resto)."""
    t = re.sub(r'^(I|IMP)/', '', norm(titulo)).replace('CAOACHERY', 'CAOACHERY ').replace('SEDAN1.6FLEX', 'SEDAN 1.6 FLEX').replace('M. BENZ', 'M.BENZ')
    cab = re.split(r'[/ ]', t)[0]
    barra, espaco = t.find('/'), (t.find(' ') if ' ' in t else 99)
    resto = t.split('/', 1)[1].strip() if barra != -1 and barra < espaco else t[len(cab):].strip().lstrip('/ ')
    nome = MARCAS.get(cab)
    if not nome:
        return None, resto
    for mk, cod in marcas_fipe.items():
        if mk == nome or mk.startswith(nome):
            return cod, resto
    return None, resto


def modelo_do_titulo(titulo):
    """'I/FORD FUSION TITGTDIFWD' -> 'FUSION TITGTDIFWD' · 'VW/NOVO FOX' -> 'NOVO FOX'."""
    t = re.sub(r'^(I|IMP)/', '', (titulo or '').upper()).strip()
    cab = t.split(' ', 1)[0]
    if '/' in cab:
        return t.split('/', 1)[1]
    return t.split(' ', 1)[1] if ' ' in t else t


def cilindradas(txt):
    return set(re.findall(r'(?<![\d.])([1-6]\.\d)(?![\d])', ' '.join(tokens(txt))))


def modelo_confere(titulo, modelo_fipe):
    """o nome do modelo do título precisa aparecer no modelo FIPE (evita ADV 160 -> HR-V, FOX -> Gol)
    e, se os dois dizem o motor, o motor tem que ser o mesmo (Q3 2.0 -> RS Q3 2.5 não confere)."""
    if not modelo_fipe:
        return False
    tok = [x for x in re.split(r'[^A-Z0-9]+', modelo_do_titulo(titulo)) if len(x) >= 2 and x not in ('NOVO', 'NOVA', 'NEW', 'GRAND')]
    if tok:
        alvo = re.split(r'[^A-Z0-9]+', modelo_fipe.upper())
        junto = re.sub(r'[^A-Z0-9]', '', modelo_fipe.upper())
        nome_ok = any(a == tok[0] or (len(tok[0]) >= 4 and a.startswith(tok[0])) or (len(a) >= 4 and tok[0].startswith(a)) for a in alvo) \
            or (len(tok[0]) >= 3 and tok[0] in junto)
        if not nome_ok:
            return False
    ct, cf = cilindradas(modelo_do_titulo(titulo)), cilindradas(modelo_fipe)
    return not (ct and cf and not (ct & cf))
