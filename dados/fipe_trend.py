import json, os, sys, time, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import fipe_match as fm
V2 = 'https://fipe.parallelum.com.br/api/v2/cars'
CF = os.path.join(D, 'fipe_oficial_cache.json')
cache = json.load(open(CF, encoding='utf-8')) if os.path.exists(CF) else {}
def get(u):
    if u in cache: return cache[u]
    for k in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))
            cache[u] = r; json.dump(cache, open(CF, 'w', encoding='utf-8'), ensure_ascii=False); time.sleep(0.35); return r
        except Exception as e:
            err = e; time.sleep(4 + 3 * k)
    return {'erro': str(err)}

def codes_for(title, year):
    r = fm.rule_for(title)
    if not r: return None
    brand, req, exc, code = r
    bc = fm.marcas.get(brand)
    mods = fm.get(f'{fm.B}/marcas/{bc}/modelos')['modelos']
    cands = [m for m in mods if int(m['codigo']) == code] if code else \
            [m for m in mods if all(fm.norm(t).strip() in fm.norm(m['nome']) for t in req) and not any(fm.norm(x).strip() in fm.norm(m['nome']) for x in exc)]
    for m in sorted(cands, key=lambda m: len(m['nome'])):
        anos = fm.get(f"{fm.B}/marcas/{bc}/modelos/{m['codigo']}/anos")
        if any(a['codigo'].startswith(str(year)) for a in anos):
            return bc, int(m['codigo'])
    return None

import urllib.parse
def post(path, data):
    key = path + '|' + json.dumps(data, sort_keys=True)
    if key in cache: return cache[key]
    for k in range(5):
        try:
            req = urllib.request.Request('https://veiculos.fipe.org.br/api/veiculos/' + path, data=urllib.parse.urlencode(data).encode(), headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://veiculos.fipe.org.br/'})
            r = json.load(urllib.request.urlopen(req, timeout=30)); cache[key] = r
            json.dump(cache, open(CF, 'w', encoding='utf-8'), ensure_ascii=False); time.sleep(0.15); return r
        except Exception as e:
            err = e; time.sleep(3 + 3 * k)
    return {'erro': str(err)}

def price(bc, mc, year, ref):
    anos = post('ConsultarAnoModelo', {'codigoTipoVeiculo': 1, 'codigoTabelaReferencia': 339, 'codigoMarca': bc, 'codigoModelo': mc})
    if not isinstance(anos, list): return None
    v = [a['Value'] for a in anos if a['Value'].startswith(str(year) + '-')]
    if not v: return None
    comb = int(v[0].split('-')[1])
    r = post('ConsultarValorComTodosParametros', {'codigoTabelaReferencia': int(ref), 'codigoTipoVeiculo': 1, 'codigoMarca': bc, 'codigoModelo': mc,
             'anoModelo': year, 'codigoTipoCombustivel': comb, 'tipoVeiculo': 'carro', 'tipoConsulta': 'tradicional'})
    if not isinstance(r, dict) or not r.get('Valor'): return None
    return float(r['Valor'].replace('R$', '').replace('.', '').replace(',', '.').strip())

# lista de carros: chave -> (bc, mc, ano)
items = {}
fr = json.load(open(os.path.join(D, 'freitas.json'), encoding='utf-8'))
so = json.load(open(os.path.join(D, 'sodre.json'), encoding='utf-8'))
for r in fr:
    y = int(r[3].split('/')[1]); c = codes_for(r[2], y)
    if c: items[f'F{r[0]}-{r[1]}'] = (c[0], c[1], y)
for r in so:
    y = int(r['y'].split('/')[1]); c = codes_for(r['t'], y)
    if c: items[f"S{r['a']}-{r['lid']}"] = (c[0], c[1], y)
# overrides corrigidos pelos revisores
items['S29249-2830932'] = (161, 9162, 2022)   # Tiggo 8 TXS
VIP = [(204,23,11617,2026),(217,23,11617,2026),(207,59,8325,2023),(208,48,8023,2026),(214,48,8023,2024),(221,48,8023,2025),(173,48,8023,2025),
(212,21,11263,2026),(218,21,9228,2024),(222,21,7540,2024),(229,21,7540,2026),(230,21,7540,2026),(37,21,7540,2020),(179,21,7540,2023),(198,21,7540,2023),
(228,59,11468,2026),(236,48,10974,2025),(237,21,9990,2025),(241,26,9906,2026),(14,26,6436,2015),(136,26,6205,2017),(39,22,6915,2020),(131,22,6915,2020),(180,22,6915,2019),
(51,161,9040,2021),(80,59,8325,2020),(81,48,4387,2016),(100,185,9890,2022),(113,43,7168,2016),(162,21,7475,2019),(165,23,8949,2024),(183,23,6232,2016),(302,26,6433,2015)]
for lote, b, m, y in VIP: items[f'V{lote}'] = (b, m, y)

REF_NOW, REF_6M = '339', '333'
out = {}
for k, (b, m, y) in items.items():
    now = price(b, m, y, REF_NOW); old = price(b, m, y, REF_6M)
    z_now = price(b, m, 32000, REF_NOW); z_old = price(b, m, 32000, REF_6M)
    out[k] = {'now': now, 'old': old, 'zero_now': z_now, 'zero_old': z_old, 'b': b, 'm': m, 'y': y}
    print(k, out[k], flush=True)
json.dump(out, open(os.path.join(D, 'fipe_trend.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('fim', len(out))
