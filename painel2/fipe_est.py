"""Estimativa só pela FIPE oficial para lotes que não estão na planilha (regra fixa do usuário):
limite (máximo) = (FIPE × (1 − desconto) − taxa) / 1,05 · ótimo ≤ 70% do máximo · bom ≤ 85% · NUNCA frete/transferência/reparo.
"""
import os, re, sys

D = os.path.dirname(os.path.abspath(__file__))
COMISSAO = 0.05
TAXA_PADRAO = 2350
DESC_LIMPO, DESC_SINISTRO = 0.20, 0.35

MOTO = re.compile(r'^(I/|IMP/)?(HONDA|YAMAHA|SUZUKI|KAWASAKI|DAFRA|SHINERAY|TRIUMPH|HARLEY|HARLEY-DAVIDSON|BMW|KTM|DUCATI|ROYAL ENFIELD|HAOJUE|BULL|MOTTU|AVELLOZ)/'
                  r'(CG|ADV|BIZ|POP|CB|CBR|XRE|PCX|NXR|ELITE|NC|XR|FAZER|FACTOR|YBR|NMAX|XMAX|MT|LANDER|CROSSER|BURGMAN|GSX|V-STROM|NINJA|Z\d|R\d|G \d|F \d|'
                  r'S \d|TIGER|STREET|FLUO|NEO|SH|CRF|TENERE|XTZ|DK|NH|DR|JET|WORKER|SPEED|DUKE|SCRAMBLER|METEOR|HUNTER|CLASSIC)', re.I)
CAMINHAO = re.compile(r'^(I/|IMP/)?(SCANIA|IVECO|VOLVO/(FH|FM|VM|NH)|M\.? ?BENZ/(ATEGO|ACCELO|AXOR|ACTROS|L ?\d|LS|ATRON|\d)|MB/(ATEGO|ACCELO|AXOR|ACTROS)|'
                      r'SR/|REB/|VW/(\d{1,2}[.\d]*|CONSTELLATION|DELIVERY|WORKER|METEOR)|FORD/CARGO|INTERNATIONAL|DAF/|FOTON/|AGRALE/|JAC/T\d|HYUNDAI/HD)', re.I)

def tipo_veiculo(titulo):
    t = (titulo or '').upper().strip()
    if MOTO.match(t): return 'moto'
    if CAMINHAO.match(t): return 'caminhao'
    return 'carro'

def _modelo_do_titulo(titulo):
    """'I/FORD FUSION TITGTDIFWD' -> 'FUSION TITGTDIFWD' · 'VW/NOVO FOX' -> 'NOVO FOX'."""
    t = re.sub(r'^(I|IMP)/', '', (titulo or '').upper()).strip()
    cab = t.split(' ', 1)[0]
    if '/' in cab: return t.split('/', 1)[1]
    return t.split(' ', 1)[1] if ' ' in t else t          # 'FORD FUSION ...': tira a marca

def _cilindradas(txt):
    import sys; sys.path.insert(0, os.path.join(D, '..', 'dados'))
    from bt_fipe import tokens
    return set(re.findall(r'(?<![\d.])([1-6]\.\d)(?![\d])', ' '.join(tokens(txt))))

def modelo_confere(titulo, modelo_fipe):
    """o nome do modelo do título precisa aparecer no modelo FIPE (evita ADV 160 -> HR-V, FOX -> Gol)
    e, se os dois dizem o motor, o motor tem que ser o mesmo (Q3 2.0 -> RS Q3 2.5 não confere)."""
    if not modelo_fipe: return False
    tok = [x for x in re.split(r'[^A-Z0-9]+', _modelo_do_titulo(titulo)) if len(x) >= 2 and x not in ('NOVO', 'NOVA', 'NEW', 'GRAND')]
    if tok:
        alvo = re.split(r'[^A-Z0-9]+', modelo_fipe.upper())
        junto = re.sub(r'[^A-Z0-9]', '', modelo_fipe.upper())
        nome_ok = any(a == tok[0] or (len(tok[0]) >= 4 and a.startswith(tok[0])) or (len(a) >= 4 and tok[0].startswith(a)) for a in alvo)             or (len(tok[0]) >= 3 and tok[0] in junto)
        if not nome_ok: return False
    ct, cf = _cilindradas(_modelo_do_titulo(titulo)), _cilindradas(modelo_fipe)
    return not (ct and cf and not (ct & cf))

def faixa(fipe, status='', taxa=TAXA_PADRAO, desconto=None):
    sinistro = 'SINISTRO' in (status or '').upper() or 'SUCATA' in (status or '').upper()
    desc = desconto if desconto is not None else (DESC_SINISTRO if sinistro else DESC_LIMPO)
    mx = max(0, (fipe * (1 - desc) - taxa) / (1 + COMISSAO))
    return dict(fipe=fipe, taxa=taxa, desconto=desc, bom=round(mx * 0.70), medio=round(mx * 0.85), maximo=round(mx), sinistro=sinistro)

def estimar(titulo, ano, status=''):
    """-> (dados|None, confere, aviso). Consulta a FIPE oficial (com cache em ../dados/fipe_oficial_cache.json)."""
    sys.path.insert(0, os.path.join(D, '..', 'dados'))
    import bt_fipe
    try: ano_mod = int(str(ano).split('/')[-1])
    except ValueError: return None, None, 'ano do lote não lido'
    r = bt_fipe.match(titulo, ano_mod)
    if r and r.get('modelo') and not modelo_confere(titulo, r['modelo']):
        limpo = re.sub(r'/(NOVO|NOVA|NEW) ', '/', titulo.upper())      # 'VW/NOVO FOX' -> 'VW/FOX' (a FIPE trazia 'Gol (novo)')
        if limpo != titulo.upper(): r = bt_fipe.match(limpo, ano_mod) or r
    try: bt_fipe.save()
    except Exception: pass
    if not r or not r.get('now'): return None, None, 'não achei este carro na tabela FIPE'
    ok = modelo_confere(titulo, r['modelo'])
    if not ok: return None, False, f'FIPE achou "{r["modelo"]}", que não confere com o título — sem estimativa'
    fx = faixa(r['now'], status)
    fx.update(nome=r['modelo'].title(), modelo_fipe=r['modelo'], estimada=True,
              defeito='estimativa: só FIPE, sem ver defeitos/documento' + (' · lote SINISTRO/SUCATA (desconto 35%)' if fx.pop('sinistro') else ''))
    return fx, True, None

# ---------------- motos e caminhões (FIPE oficial, tipo 2 e 3) ----------------
TIPOS = {'carro': (1, 'carro'), 'moto': (2, 'moto'), 'caminhao': (3, 'caminhao')}

def fipe_tipo(titulo, ano, veiculo):
    """-> {'modelo','now'} ou None. Mesma lógica do carro, mas na tabela de motos/caminhões."""
    sys.path.insert(0, os.path.join(D, '..', 'dados'))
    import bt_fipe
    cod, nome = TIPOS[veiculo]
    ref = bt_fipe.REF
    marcas = bt_fipe.post('ConsultarMarcas', {'codigoTabelaReferencia': ref, 'codigoTipoVeiculo': cod})
    if not isinstance(marcas, list): return None
    t = re.sub(r'^(I|IMP)/', '', titulo.upper())
    marca_tit = re.split(r'[/ ]', t)[0].replace('M.BENZ', 'MERCEDES').replace('VW', 'VOLKSWAGEN')
    m = next((x for x in marcas if bt_fipe.norm(x['Label']).startswith(marca_tit[:5]) or marca_tit[:5] in bt_fipe.norm(x['Label'])), None)
    if not m: return None
    mods = bt_fipe.post('ConsultarModelos', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': ref, 'codigoMarca': m['Value']})
    mods = mods.get('Modelos', []) if isinstance(mods, dict) else []
    tk = [x for x in re.split(r'[^A-Z0-9]+', _modelo_do_titulo(titulo)) if x]
    if not tk: return None
    def nota(lab):
        lt = re.split(r'[^A-Z0-9]+', bt_fipe.norm(lab))
        return sum(1 for x in tk if x in lt) + (2 if tk[0] in lt or (len(tk) > 1 and tk[0] + tk[1] in ''.join(lt)) else 0)
    try: ano_mod = int(str(ano).split('/')[-1])
    except ValueError: return None
    for md in sorted(mods, key=lambda x: -nota(x['Label']))[:15]:
        if nota(md['Label']) < 2: break
        anos = bt_fipe.post('ConsultarAnoModelo', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': ref, 'codigoMarca': m['Value'], 'codigoModelo': md['Value']})
        av = [a['Value'] for a in anos if isinstance(anos, list) and a['Value'].startswith(f'{ano_mod}-')] if isinstance(anos, list) else []
        if not av: continue
        r = bt_fipe.post('ConsultarValorComTodosParametros', {'codigoTabelaReferencia': ref, 'codigoTipoVeiculo': cod, 'codigoMarca': m['Value'],
                         'codigoModelo': md['Value'], 'anoModelo': ano_mod, 'codigoTipoCombustivel': int(av[0].split('-')[1]),
                         'tipoVeiculo': nome, 'tipoConsulta': 'tradicional'})
        if isinstance(r, dict) and r.get('Valor'):
            try: bt_fipe.save()
            except Exception: pass
            return {'modelo': md['Label'], 'now': float(r['Valor'].replace('R$', '').replace('.', '').replace(',', '.').strip())}
    return None

# ---------------- versões FIPE candidatas (para escolher quando a automática não confere) ----------------
def opcoes(titulo, ano, maximo=10):
    """-> [{'modelo','valor','confere','nota'}] das versões FIPE da marca/ano parecidas com o título (só carros)."""
    sys.path.insert(0, os.path.join(D, '..', 'dados'))
    import bt_fipe
    try: ano_mod = int(str(ano).split('/')[-1])
    except ValueError: return []
    bc, rest = bt_fipe.brand_of(titulo)
    if not bc: return []
    tk = bt_fipe.tokens(rest)
    if not tk: return []
    cil = _cilindradas(_modelo_do_titulo(titulo))
    cands = []
    for m in bt_fipe.models(bc):
        lt = bt_fipe.tokens(m['Label'])
        if tk[0] not in lt and not (len(tk[0]) >= 4 and tk[0][:4] in bt_fipe.norm(m['Label'])): continue
        nota = sum(1 for t in tk if t in lt) + (2 if cil and cil & _cilindradas(m['Label']) else 0) - 0.1 * max(0, len(lt) - len(tk))
        cands.append((nota, m))
    out = []
    for nota, m in sorted(cands, key=lambda x: -x[0])[:maximo * 2]:
        ys = bt_fipe.years(bc, int(m['Value']))
        yv = [y['Value'] for y in ys if y['Value'].startswith(f'{ano_mod}-')]
        if not yv: continue
        v = bt_fipe.price(bc, int(m['Value']), ano_mod, bt_fipe.REF, int(yv[0].split('-')[1]))
        if v: out.append(dict(modelo=m['Label'], valor=v, confere=modelo_confere(titulo, m['Label']), nota=round(nota, 2)))
        if len(out) >= maximo: break
    try: bt_fipe.save()
    except Exception: pass
    return sorted(out, key=lambda o: (not o['confere'], -o['nota']))
