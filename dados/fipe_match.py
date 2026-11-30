import json, re, time, urllib.request, sys, os, unicodedata
D = os.path.dirname(os.path.abspath(__file__))
B = 'https://parallelum.com.br/fipe/api/v1/carros'
CACHE = os.path.join(D, 'fipe_cache.json')
cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}

def get(u):
    if u in cache: return cache[u]
    for i in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))
            cache[u] = r; json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
            time.sleep(0.4); return r
        except Exception as e:
            err = e; time.sleep(3 + i * 2)
    raise err

def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    return ' ' + re.sub(r'\s+', ' ', s) + ' '

# regra: (regex no título do leilão, marca FIPE, tokens obrigatórios, tokens proibidos, código fixo opcional)
RULES = [
 (r'RAMPAGE', 'RAM', ['RAMPAGE', 'REBEL'], [], None),
 (r'COMPASS LONG T$', 'Jeep', [], [], 9457),
 (r'COMPASS LONG TF', 'Jeep', [], [], 9457),
 (r'COMPASS SPORT TF', 'Jeep', ['COMPASS', 'SPORT', 'T270'], [], None),
 (r'COMPASS LONGITUDE F', 'Jeep', ['COMPASS', 'LONGITUDE', '2.0', 'FLEX'], ['DIESEL', 'TB'], None),
 (r'PULSE DRIVE AT', 'Fiat', ['PULSE', 'DRIVE', '1.3', 'AUT'], [], None),
 (r'FUSION TIT', 'Ford', [], [], 6382),
 (r'ONIX PLUS 10TAT LTZ', 'GM - Chevrolet', [], [], 8827),
 (r'ONIX PLUS 10TAT LT1|ONIX PLUS 1.0 TURBO LT1 AT', 'GM - Chevrolet', [], [], 8825),
 (r'ONIX PLUS 10TMT LT1', 'GM - Chevrolet', [], [], 8826),
 (r'ONIX PLUS 10MT LT1', 'GM - Chevrolet', [], [], 8950),
 (r'TORO FREEDOM', 'Fiat', [], [], 7475),
 (r'ONIX 1.0MT LT$', 'GM - Chevrolet', [], [], 6232),
 (r'ONIX 10MT JOYE', 'GM - Chevrolet', [], [], 7691),
 (r'ONIX 10MT LT2|ONIX 1.0 LT2', 'GM - Chevrolet', [], [], 8949),
 (r'ARGO TREKKING 1.3', 'Fiat', ['ARGO', 'TREKKING', '1.3'], ['AUT'], None),
 (r'ARGO DRIVE 1.0', 'Fiat', ['ARGO', 'DRIVE', '1.0'], ['1.3', 'GSR'], None),
 (r'POLO MF|POLO MA', 'VW - VolksWagen', ['POLO', '1.0', 'FLEX', '12V', '5P'], ['TSI', 'TRACK', 'HIGHLINE', 'COMFORT', 'SENSE', 'GTS', 'MSI', 'BEATS'], None),
 (r'POLO CL AD', 'VW - VolksWagen', [], [], 8068),
 (r'POLO TRACK', 'VW - VolksWagen', ['POLO', 'TRACK'], [], None),
 (r'VIRTUS CL AD', 'VW - VolksWagen', [], [], 8185),
 (r'VIRTUS HL', 'VW - VolksWagen', ['VIRTUS', 'HIGHLINE'], [], None),
 (r'KWID ZEN', 'Renault', [], [], 8023),
 (r'KWID INTENS', 'Renault', [], [], 8021),
 (r'KWID OUTSID', 'Renault', [], [], 8701),
 (r'COROLLA XEI 20', 'Toyota', ['COROLLA', 'XEI', '2.0'], ['HYBRID', 'HIBR'], None),
 (r'SANDERO SEDITION', 'Renault', ['SANDERO', 'S EDITION'], [], None),
 (r'SANDERO EXPR 10', 'Renault', ['SANDERO', 'EXPRESSION', '1.0'], [], None),
 (r'SANDERO AUTH', 'Renault', ['SANDERO', 'AUTHENTIQUE', '1.0'], [], None),
 (r'KA SE PLUS AT1.5SDC', 'Ford', [], [], 8446),
 (r'KA SE 1.5 SD', 'Ford', [], [], 6920),
 (r'KA SE PLUS 1.0 SD|KA SE 1.0 SD|KA SE 1.0 SEDAN', 'Ford', [], [], 6919),
 (r'KA SE PLUS 1.0 HA|KA SE 1.0 HA', 'Ford', [], [], 6915),
 (r'VELAR', 'Land Rover', [], [], 8497),
 (r'XC40 T5', 'Volvo', [], [], 8254),
 (r'UNO ATTRACTIVE', 'Fiat', ['UNO', 'ATTRACTIVE', '1.0'], [], None),
 (r'UNO DRIVE', 'Fiat', ['UNO', 'DRIVE', '1.0'], [], None),
 (r'ETIOS SD XS', 'Toyota', ['ETIOS', 'XS', 'SEDAN', 'AUT'], [], None),
 (r'ETIOS SD X VSC', 'Toyota', ['ETIOS', ' X ', 'SEDAN', 'AUT'], [], None),
 (r'KICKS S MT', 'Nissan', ['KICKS', ' S ', 'MEC'], [], None),
 (r'KICKS S DRCT', 'Nissan', ['KICKS', ' S ', 'DIRECT'], [], None),
 (r'FOX CONNECT', 'VW - VolksWagen', ['FOX', 'CONNECT'], [], None),
 (r'FOX TL|FOX 1.0 TRENDLINE', 'VW - VolksWagen', ['FOX', 'TRENDLINE', '1.0'], [], None),
 (r'HB20 1.6A COMF', 'Hyundai', [], [], 6206),
 (r'HB20 1.6 COMFORT', 'Hyundai', [], [], 6207),
 (r'HB20 10M COMFORT', 'Hyundai', [], [], 9906),
 (r'HB20 1.0M UNIQUE', 'Hyundai', [], [], 8317),
 (r'HB20 10M VISION', 'Hyundai', [], [], 8855),
 (r'LOGAN ZEN', 'Renault', [], [], 8790),
 (r'LOGAN LIFE', 'Renault', [], [], 8789),
 (r'QQ', 'Caoa Chery/Chery', ['QQ', '1.0'], [], None),
 (r'COBALT 18A LTZ', 'GM - Chevrolet', ['COBALT', 'LTZ', '1.8', 'AUT'], [], None),
 (r'V-DRIVE', 'Nissan', ['V-DRIVE', '1.0'], [], None),
 (r'MOBI LIKE', 'Fiat', [], [], 7540),
 (r'MOBI EASY', 'Fiat', [], [], 7538),
 (r'C4CACTUS FEEL PK', 'Citroën', ['CACTUS', 'FEEL', 'PACK'], [], None),
 (r'C4CACTUS FEEL AT', 'Citroën', ['CACTUS', 'FEEL', 'AUT'], ['PACK', 'BUSINESS'], None),
 (r'C4CACTUS XSE', 'Citroën', [], [], 9609),
 (r'208 LIKE', 'Peugeot', ['208', 'LIKE', '1.0'], [], None),
 (r'SPIN 18L AT PREMIER', 'GM - Chevrolet', ['SPIN', 'PREMIER'], [], None),
 (r'SPIN 1.8 LS', 'GM - Chevrolet', ['SPIN', 'LS', 'MEC'], [], None),
 (r'PRISMA 10MT JOYE', 'GM - Chevrolet', ['PRISMA', 'JOY'], [], None),
 (r'CRONOS DRIVE 1.0', 'Fiat', [], [], 9989),
 (r'MARCH 10S', 'Nissan', ['MARCH', ' S ', '1.0'], ['SV', 'SL'], None),
 (r'GOL 1.0L MC4', 'VW - VolksWagen', ['GOL', '1.0', 'FLEX', '12V', '5P'], ['TRACK', 'LAST', 'TRENDLINE', 'COMFORTLINE'], None),
 (r'AMAROK', 'VW - VolksWagen', ['AMAROK', 'SE', '4X4'], [], None),
 (r'SAVEIRO RB MBVS', 'VW - VolksWagen', ['SAVEIRO', 'ROBUST'], ['CD'], None),
 (r'SAVEIRO CS ROBUST', 'VW - VolksWagen', ['SAVEIRO', 'ROBUST'], ['CD'], None),
 (r'NIVUS CL', 'VW - VolksWagen', ['NIVUS', 'COMFORTLINE'], [], None),
 (r'TIGGO 8', 'Caoa Chery', [], [], 9924),
 (r'T-CROSS SENSE', 'VW - VolksWagen', ['T-CROSS', 'SENSE'], [], None),
 (r'VERSA 1.0', 'Nissan', [], [], 7166),
]

def rule_for(title):
    t = title.upper().replace('CHEV/', '').replace('CHEVROLET/', '')
    for rx, brand, req, exc, code in RULES:
        if re.search(rx, t):
            return brand, req, exc, code
    return None

marcas = {m['nome']: m['codigo'] for m in get(B + '/marcas')}

def match(title, year):
    r = rule_for(title)
    if not r: return {'err': 'sem regra'}
    brand, req, exc, code = r
    bc = marcas.get(brand)
    if not bc: return {'err': 'marca ' + brand}
    mods = get(f'{B}/marcas/{bc}/modelos')['modelos']
    if code:
        cands = [m for m in mods if int(m['codigo']) == code]
    else:
        cands = [m for m in mods if all(norm(t).strip() in norm(m['nome']) for t in req) and not any(norm(x).strip() in norm(m['nome']) for x in exc)]
    tried = []
    for m in sorted(cands, key=lambda m: len(m['nome'])):
        anos = get(f"{B}/marcas/{bc}/modelos/{m['codigo']}/anos")
        a = [x['codigo'] for x in anos if x['codigo'].startswith(str(year))]
        tried.append(m['nome'])
        if a:
            p = get(f"{B}/marcas/{bc}/modelos/{m['codigo']}/anos/{a[0]}")
            return {'modelo': p['Modelo'], 'valor': float(p['Valor'].replace('R$', '').replace('.', '').replace(',', '.')), 'ref': p['MesReferencia'], 'cands': len(cands)}
    return {'err': 'sem ano', 'tried': tried[:5]}

if __name__ == '__main__':
    fr = json.load(open(os.path.join(D, 'freitas.json'), encoding='utf-8'))
    so = json.load(open(os.path.join(D, 'sodre.json'), encoding='utf-8'))
    out = {}
    for r in fr:
        k = f'F{r[0]}-{r[1]}'; y = int(r[3].split('/')[1])
        out[k] = match(r[2], y); print(k, r[2], y, out[k], flush=True)
    for r in so:
        k = f"S{r['a']}-{r['lid']}"; y = int(r['y'].split('/')[1])
        out[k] = match(r['t'], y); print(k, r['t'], y, out[k], flush=True)
    json.dump(out, open(os.path.join(D, 'fipe_new.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
