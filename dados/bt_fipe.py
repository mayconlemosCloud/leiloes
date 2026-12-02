import json, os, re, sys, time, urllib.request, urllib.parse, unicodedata
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
CF = os.path.join(D, 'fipe_oficial_cache.json')
cache = json.load(open(CF, encoding='utf-8')) if os.path.exists(CF) else {}
def post(path, data):
    key = path + '|' + json.dumps(data, sort_keys=True)
    if key in cache: return cache[key]
    if os.environ.get('OFFLINE'): return {}
    for k in range(5):
        try:
            req = urllib.request.Request('https://veiculos.fipe.org.br/api/veiculos/' + path, data=urllib.parse.urlencode(data).encode(), headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://veiculos.fipe.org.br/'})
            r = json.load(urllib.request.urlopen(req, timeout=30)); cache[key] = r; time.sleep(0.12); return r
        except Exception as e:
            err = e; time.sleep(3 + 3 * k)
    return {'erro': str(err)}
def save():
    json.dump(cache, open(CF + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(CF + '.tmp', CF)
def norm(s): return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()

def ref_atual():
    """código da tabela FIPE mais nova (muda todo mês). FIPE_REF fixa um mês; OFFLINE usa a de novembro/2026 (a do cache dos testes)."""
    if os.environ.get('FIPE_REF'): return int(os.environ['FIPE_REF'])
    if os.environ.get('OFFLINE'): return 339
    try:
        req = urllib.request.Request('https://veiculos.fipe.org.br/api/veiculos/ConsultarTabelaDeReferencia', data=b'',
                                     headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://veiculos.fipe.org.br/'})
        t = json.load(urllib.request.urlopen(req, timeout=20))
        return max(int(x['Codigo']) for x in t)
    except Exception:
        return 339
REF = ref_atual()
marcas = {norm(m['Label']): int(m['Value']) for m in post('ConsultarMarcas', {'codigoTabelaReferencia': REF, 'codigoTipoVeiculo': 1})}
BR = {'CHEV': 'GM - CHEVROLET', 'CHEVROLET': 'GM - CHEVROLET', 'GM': 'GM - CHEVROLET', 'VW': 'VW - VOLKSWAGEN', 'FIAT': 'FIAT', 'FORD': 'FORD', 'RENAULT': 'RENAULT',
      'HYUNDAI': 'HYUNDAI', 'NISSAN': 'NISSAN', 'TOYOTA': 'TOYOTA', 'JEEP': 'JEEP', 'CITROEN': 'CITROEN', 'PEUGEOT': 'PEUGEOT', 'HONDA': 'HONDA',
      'CHERY': 'CAOA CHERY/CHERY', 'CAOACHERY': 'CAOA CHERY', 'MMC': 'MITSUBISHI', 'KIA': 'KIA MOTORS', 'BMW': 'BMW', 'AUDI': 'AUDI', 'VOLVO': 'VOLVO',
      'LR': 'LAND ROVER', 'RAM': 'RAM', 'BYD': 'BYD', 'GWM': 'GWM', 'JAC': 'JAC', 'SUZUKI': 'SUZUKI', 'MERCEDES': 'MERCEDES-BENZ', 'M.BENZ': 'MERCEDES-BENZ', 'LIFAN': 'LIFAN', 'DODGE': 'DODGE',
      'LEXUS': 'LEXUS', 'MINI': 'MINI', 'SSANGYONG': 'SSANGYONG', 'PORSCHE': 'PORSCHE', 'SUBARU': 'SUBARU', 'CHRYSLER': 'CHRYSLER', 'JAGUAR': 'JAGUAR'}
def brand_of(tit):
    t = re.sub(r'^(I|IMP)/', '', norm(tit)).replace('CAOACHERY', 'CAOACHERY ').replace('SEDAN1.6FLEX', 'SEDAN 1.6 FLEX').replace('M. BENZ', 'M.BENZ')
    head = re.split(r'[/ ]', t)[0]
    if '/' in t.split(' ')[0] or (t.find('/') != -1 and t.find('/') < (t.find(' ') if ' ' in t else 99)):
        rest = t.split('/', 1)[1].strip()
    else:
        rest = t[len(head):].strip().lstrip('/ ')
    name = BR.get(head)
    if not name: return None, rest
    for mk in marcas:
        if mk == name or mk.startswith(name): return marcas[mk], rest
    return None, rest
def models(bc):
    r = post('ConsultarModelos', {'codigoTipoVeiculo': 1, 'codigoTabelaReferencia': REF, 'codigoMarca': bc})
    return r.get('Modelos', []) if isinstance(r, dict) else []
def years(bc, mc):
    r = post('ConsultarAnoModelo', {'codigoTipoVeiculo': 1, 'codigoTabelaReferencia': REF, 'codigoMarca': bc, 'codigoModelo': mc})
    return r if isinstance(r, list) else []
def price(bc, mc, year, ref, comb):
    r = post('ConsultarValorComTodosParametros', {'codigoTabelaReferencia': ref, 'codigoTipoVeiculo': 1, 'codigoMarca': bc, 'codigoModelo': mc, 'anoModelo': year,
             'codigoTipoCombustivel': comb, 'tipoVeiculo': 'carro', 'tipoConsulta': 'tradicional'})
    return float(r['Valor'].replace('R$', '').replace('.', '').replace(',', '.').strip()) if isinstance(r, dict) and r.get('Valor') else None

ABBR = [(r'\b10TAT\b', ' 1.0 TB AUT '), (r'\b10TMT\b', ' 1.0 TB MEC '), (r'\b10MT\b', ' 1.0 MEC '), (r'\b1\.0MT\b', ' 1.0 MEC '), (r'\b10M\b', ' 1.0 MEC '),
        (r'\b1\.0M\b', ' 1.0 MEC '), (r'\b16A\b', ' 1.6 AUT '), (r'\b1\.6A\b', ' 1.6 AUT '), (r'\b18A\b', ' 1.8 AUT '), (r'\b16\b', ' 1.6 '), (r'\b14\b', ' 1.4 '), (r'\b18\b', ' 1.8 '),
        (r'\b20\b', ' 2.0 '), (r'\b10\b', ' 1.0 '), (r'\b15\b', ' 1.5 '), (r'\b13\b', ' 1.3 '), (r'\bAT\d?\b', ' AUT '), (r'\bMT\b', ' MEC '), (r'\bJOYE\b', ' JOY '),
        (r'\bLT[12]\b', ' LT '), (r'\bSEDITION\b', ' S EDITION '), (r'\bEXPR\b', ' EXPRESSION '), (r'\bAUTH\b', ' AUTHENTIQUE '), (r'\bLONG\b', ' LONGITUDE '),
        (r'\bTF\b', ' T270 '), (r'\bCL\b', ' COMFORTLINE '), (r'\bHL\b', ' HIGHLINE '), (r'\bAD\b', ' AUT '), (r'\bINTENS\b', ' INTENSE '), (r'\bCOMFOR\b', ' COMFORT '),
        (r'\bCVT\b', ' AUT '), (r'\bSD\b', ' SEDAN '), (r'\bHA\b', ' '), (r'C4CACTUS', 'C4 CACTUS'), (r'HB20S', ' HB20S '), (r'\bTIT2AT\b', ' TITANIUM AUT '),
        (r'\bMPI\b', ' 1.0 '), (r'\bTRACK\b', ' TRACK '), (r'\bTCROSS\b', ' T-CROSS '), (r'\bUX250H\b', ' UX 250H ')]
def tokens(s):
    s = ' ' + norm(s) + ' '
    for a, b in ABBR: s = re.sub(a, b, s)
    return [t for t in re.split(r'[\s/]+', s) if t]
def match(tit, year):
    bc, rest = brand_of(tit)
    if not bc: return None
    tk = tokens(rest)
    if not tk: return None
    mods = models(bc)
    first = tk[0]
    cands = [m for m in mods if first in tokens(m['Label'])] or [m for m in mods if first[:4] in norm(m['Label'])]
    scored = []
    for m in cands:
        lt = tokens(m['Label'])
        sc = sum(1 for t in tk if t in lt) - 0.15 * max(0, len(lt) - len(tk))
        if 'AUT' in lt and 'AUT' not in tk: sc -= 1.2
        if 'MEC' in lt and 'AUT' in tk: sc -= 1.2
        if any(x in lt for x in ('DIESEL', 'DIES.', 'HIBRIDO', 'ELETRICO', '(HIBRIDO)', '(ELETRICO)')) and not any(x in tk for x in ('D', 'DIESEL', 'HIB', 'EV')): sc -= 1.5
        scored.append((sc, m))
    scored.sort(key=lambda x: -x[0])
    best = None
    for sc, m in scored[:40]:
        ys = years(bc, int(m['Value']))
        yv = [y['Value'] for y in ys if y['Value'].startswith(f'{year}-')]
        if yv: best = (sc, int(m['Value']), m['Label'], int(yv[0].split('-')[1]), ys); break
    if not best: return None
    sc, mc, lab, comb, ys = best
    z = [y['Value'] for y in ys if y['Value'].startswith('32000-')]
    res = dict(bc=bc, mc=mc, modelo=lab, score=round(sc, 2),
               now=price(bc, mc, year, REF, comb))
    return res

if __name__ == '__main__':
    import concurrent.futures as cf
    L = json.load(open(os.path.join(D, 'bt_8199.json'), encoding='utf-8'))
    out = {}
    def job(r):
        y = int(r['ano'].split('/')[1])
        try: return str(r['lote']), match(r['tit'], y)
        except Exception as e: return str(r['lote']), None
    done = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for k, v in ex.map(job, L):
            out[k] = v; done += 1
            if done % 20 == 0: print(done, flush=True)
    save()
    json.dump(out, open(os.path.join(D, 'bt_fipe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('ok', sum(1 for v in out.values() if v and v.get('now')), 'de', len(out))
