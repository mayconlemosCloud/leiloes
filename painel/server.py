"""Painel ao vivo dos leilões da Freitas.
Lista de lotes (1x/min) + lance/status ao vivo só do lote atual e do próximo (modo leve: a Freitas bloqueia quem consulta demais).
O lote atual vem do áudio da live (transcricao.py); faixas de faixas.json / estudo.json / estimadas.json.
Uso: python server.py   -> abra http://localhost:8765/?leilao=8204
"""
import html, json, os, re, sys, threading, time, urllib.request
from datetime import datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import transcricao, hls_proxy, vod, quadro
from valores import valores_falados
VIDEO = os.environ.get('VIDEO', 'auto')  # 'auto' = acha a live de agora no canal da Freitas

D = os.path.dirname(os.path.abspath(__file__))
PORTA = int(os.environ.get('PORT', 8765))
INTERVALO = 10  # segundos entre consultas
FAIXAS = json.load(open(os.path.join(D, 'faixas.json'), encoding='utf-8'))
URL = ('https://www.freitasleiloeiro.com.br/Leiloes/ListarLotes?LeilaoId={id}&Nome=&Lote=&Categoria=1&TipoLoteId=0&FaixaValor=0&Condicao='
       '&PatioId=0&AnoModeloMin=0&AnoModeloMax=0&ArCondicionado=false&DirecaoAssistida=false&Tag=&ClienteSclId=0&PageNumber=1&TopRows=1000')
# "tempered" (?!...): um lote fora do padrão (status com hífen, sem PLACA, sucata...) nunca rouba o valor do lote seguinte
N = r'(?:(?! \d{3} \d\d/\d\d/\d{4} ).)'
RX = re.compile(r'(?<!\d)(\d{3}) (\d\d/\d\d/\d{4}) (\d\d:\d\d) (' + N + r'+?), (\d\d)/(\d\d), ' + N +
                r'*? R\$ ([\d.,]+) (Maior lance|Lance Inicial) (\S+) (' + N + r'+?) *(?= \d{3} \d\d/\d\d/\d{4}|$)')
RX_DATA = re.compile(r'(?<!\d)\d{3} \d\d/\d\d/\d{4} \d\d:\d\d ')

estado = {}       # leilao -> {'atualizado': ts, 'erro': str, 'lotes': {lote: {...}}}
quero = {'8204': time.time()}   # leilões acompanhados -> último pedido do navegador (some após 5 min sem pedido)
trava = threading.Lock()

def baixar(lid):
    h = urllib.request.urlopen(urllib.request.Request(URL.format(id=lid), headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read().decode('utf-8', 'ignore')
    h = re.sub(r'<script.*?</script>', ' ', h, flags=re.S)
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))
    lotes = {}
    for m in RX.finditer(t):
        lotes[int(m.group(1))] = dict(lote=int(m.group(1)), titulo=m.group(4), ano=f'20{m.group(5)}/20{m.group(6)}',
                                      valor=float(m.group(7).replace('.', '').replace(',', '.')), tem_lance=m.group(8) == 'Maior lance',
                                      status=m.group(10).strip().upper())
    total = len(RX_DATA.findall(t))
    return lotes, (f'{total - len(lotes)} lote(s) da lista não foram lidos' if total > len(lotes) else None)

BASE = 'https://www.freitasleiloeiro.com.br/Leiloes/'
FINAIS = ('VENDIDO', 'CONDICIONAL', 'REPASSE', 'RETIRADO', 'SEM LICITANTE', 'BAIXA OFERTA')
final = lambda s: any(x in (s or '') for x in FINAIS)

def pegar(url, xhr=False):
    h = {'User-Agent': 'Mozilla/5.0'}
    if xhr: h['X-Requested-With'] = 'XMLHttpRequest'
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=15).read().decode('utf-8', 'ignore')

def lance_vivo(lid, n):
    r = pegar(f'{BASE}RetornarMaiorLanceLote?leilaoId={lid}&loteNumero={n}&modeloRecebePropostas=False', True)
    v = re.search(r'hdMaiorLance" value="([\d.,]+)"', r)
    dt = re.search(r'(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)', r)
    ts = datetime.strptime(dt.group(1), '%d/%m/%Y %H:%M:%S').timestamp() if dt else None
    return (float(v.group(1).replace('.', '').replace(',', '.')) if v else 0.0), ts

def status_vivo(lid, n):
    r = pegar(f'{BASE}LoteDetalhes?leilaoId={lid}&loteNumero={n}')
    m = re.search(r'id="dvStatusLote"[^>]*>\s*([^<]+?)\s*<', r)
    return html.unescape(m.group(1)).strip().upper() if m else None

# dados ao vivo já vistos de cada lote. Valem só enquanto o status da LISTA não mudar desde a consulta;
# se a lista mudar (vendeu, reabriu, recebeu lance online), a lista manda e o dado ao vivo é descartado.
vivos = {}        # (leilao, lote) -> {'valor','tem_lance','lance_ts','status','consulta','st_lista'}
base = {}         # leilao -> (quando, lotes, aviso)
audio_valido = {}  # leilao -> (lote, ts) último lote ouvido que existe na lista

def aplicar(lid, n, l):
    d = vivos.get((lid, n))
    if not d: return
    if d.get('st_lista') is not None and d['st_lista'] != l['status']:
        del vivos[(lid, n)]; return
    if d.get('valor') is not None and (d['valor'] >= l['valor'] or (d.get('consulta', 0) > base.get(lid, (0,))[0])):
        l['valor'] = d['valor']; l['tem_lance'] = d.get('tem_lance', l['tem_lance'])
    if d.get('lance_ts'): l['lance_ts'] = d['lance_ts']
    if d.get('consulta'): l['consulta_ts'] = d['consulta']
    if d.get('status'): l['status'] = d['status']

def ler_status(lid, n, st_lista):
    st = status_vivo(lid, n)
    if not st: return None
    d = vivos.setdefault((lid, n), {}); d['st_lista'] = st_lista
    if final(st): d['status'] = st
    elif 'ABERTO PARA LANCE' in st or 'LOTEAMENTO' in st: d.pop('status', None)
    else: d['status'] = 'EM PREGAO' if 'PREG' in st else 'EM PREGAO · ' + st   # DOU-LHE UMA/DUAS, HOMOLOGANDO...
    return st

def ler_lance(lid, n, st_lista):
    v, ts = lance_vivo(lid, n)
    d = vivos.setdefault((lid, n), {}); d['st_lista'] = st_lista; d['consulta'] = time.time()
    if v > 0: d.update(valor=v, tem_lance=True, lance_ts=ts)

def audio_atual(lid, lotes):
    tr = transcricao.foto()
    if tr['lote'] in lotes and (tr['lote_ts'] or 0) > time.time() - 300:
        audio_valido[lid] = (tr['lote'], tr['lote_ts'])
    a = audio_valido.get(lid)
    return a[0] if a and a[1] > time.time() - 300 else None

def ao_vivo(lid, lotes):
    for n, l in lotes.items(): aplicar(lid, n, l)
    abertos = sorted(n for n, l in lotes.items() if not final(l['status']))
    audio = audio_atual(lid, lotes)
    if audio and not final(lotes[audio]['status']):
        alvo = [audio] + [n for n in abertos if n > audio][:1]
        status_de = [audio]
        for (l2, n), d in list(vivos.items()):   # só o lote do áudio fica "em pregão"
            if l2 == lid and n != audio and 'PREGAO' in (d.get('status') or ''): d.pop('status', None)
    elif audio:   # o lote ouvido já fechou: acompanha o próximo aberto até o leiloeiro falar o número
        prox = [n for n in abertos if n > audio][:2]
        alvo, status_de = [audio] + prox, [audio] + prox[:1]
    else:
        alvo, status_de = abertos[:3], abertos[:2]
    for n in alvo:
        ler_lance(lid, n, lotes[n]['status']); time.sleep(0.3)
    for n in status_de:
        ler_status(lid, n, lotes[n]['status']); time.sleep(0.3)
    for n, l in lotes.items():
        aplicar(lid, n, l)
    return lotes

falhas = {}
def ciclo():
    while True:
        for lid, quando in list(quero.items()):
            if time.time() - quando > 300 and lid != '8204': quero.pop(lid, None); continue
            try:
                if lid not in base or time.time() - base[lid][0] > 60:
                    lotes, aviso = baixar(lid); base[lid] = (time.time(), lotes, aviso)
                novos = ao_vivo(lid, {n: dict(l) for n, l in base[lid][1].items()})
                estimar(lid, novos)
                agora = time.time(); falhas[lid] = 0
                with trava:
                    st = estado.setdefault(lid, {'lotes': {}, 'erro': None})
                    for n, l in novos.items():
                        ant = st['lotes'].get(n)
                        hist = ant['historico'] if ant else []
                        if not ant or ant['valor'] != l['valor'] or ant['status'] != l['status']:
                            hist = (hist + [[agora, l['valor'], l['status']]])[-30:]
                        l['historico'] = hist
                        l['mudou_em'] = hist[-1][0] if hist else agora
                        st['lotes'][n] = l
                    st['atualizado'] = agora; st['erro'] = base[lid][2]
            except Exception as e:
                falhas[lid] = falhas.get(lid, 0) + 1
                bloqueio = '403' in str(e) or '429' in str(e)
                pausa = min(1800, 180 * 2 ** (falhas[lid] - 1)) if bloqueio else 0
                with trava:
                    estado.setdefault(lid, {'lotes': {}})['erro'] = str(e) + (f' – site bloqueou por excesso de consultas, pausando {pausa // 60} min' if bloqueio else '')
                if lid in base: base[lid] = (time.time(), base[lid][1], base[lid][2])   # não re-baixa a lista pesada em < 60 s
                if pausa: time.sleep(pausa)
        time.sleep(INTERVALO)

# ---- faixa estimada (FIPE oficial + regra do perfil) para lotes que não estão na planilha ----
sys.path.insert(0, os.path.join(D, '..', 'dados'))
CE = os.path.join(D, 'estimadas.json')
ESTIM = json.load(open(CE, encoding='utf-8')) if os.path.exists(CE) else {}
ESTIM = {k: v for k, v in ESTIM.items() if v}            # falhas antigas são tentadas de novo
ESTUDO = json.load(open(os.path.join(D, 'estudo.json'), encoding='utf-8'))  # km, OLX, documento, chineses... da planilha
fila_est, trava_est = {}, threading.Lock()
MOTO = re.compile(r'^(HONDA|YAMAHA|SUZUKI|KAWASAKI|DAFRA|SHINERAY|TRIUMPH|HARLEY|BMW)/(CG|ADV|BIZ|POP|CB|XRE|PCX|NXR|ELITE|NC|XR|FAZER|FACTOR|YBR|NMAX|XMAX|MT|LANDER|CROSSER|BURGMAN|GSX|NINJA|Z\d|R\d|G \d|F \d)', re.I)

def estimar(lid, lotes):
    with trava_est:
        for n, l in lotes.items():
            k = f'F{lid}-{n}'
            if k not in FAIXAS['lotes'] and k not in ESTIM and not final(l['status']) and not MOTO.match(l['titulo']):
                fila_est[k] = (l['titulo'], l['ano'], l['status'])

def modelo_confere(titulo, modelo_fipe):
    """o 1º nome de modelo do título precisa aparecer no modelo FIPE (evita ADV 160 -> HR-V, FOX -> Gol)."""
    t = re.sub(r'^(I|IMP)/', '', titulo.upper()).split('/', 1)[-1]
    tok = [x for x in re.split(r'[^A-Z0-9]+', t) if len(x) >= 2 and x not in ('NOVO', 'NOVA', 'NEW', 'GRAND')]
    if not tok: return True
    alvo = re.split(r'[^A-Z0-9]+', modelo_fipe.upper())
    return any(a == tok[0] or (len(tok[0]) >= 4 and a.startswith(tok[0])) for a in alvo)

def trabalhador_est():
    import bt_fipe
    while True:
        try:
            with trava_est:
                k = min(fila_est, key=lambda x: int(x.split('-')[1])) if fila_est else None
                item = fila_est.pop(k) if k else None
            if not item: time.sleep(3); continue
            tit, ano, st = item
            r = bt_fipe.match(tit, int(ano.split('/')[1]))   # exceção aqui => não grava; tenta de novo depois
            f = None
            if r and r.get('now') and modelo_confere(tit, r['modelo']):
                sinistro = 'SINISTRO' in st or 'SUCATA' in st
                taxa, desc, com = 2350, (0.35 if sinistro else FAIXAS.get('limpo', 0.20)), FAIXAS['comissao']
                mx = max(0, (r['now'] * (1 - desc) - taxa) / (1 + com))
                f = dict(nome=r['modelo'].title(), modelo_fipe=r['modelo'], fipe=r['now'], taxa=taxa, desconto=desc,
                         bom=round(mx * 0.70), medio=round(mx * 0.85), maximo=round(mx), estimada=True,
                         defeito='estimativa: só FIPE, sem ver defeitos/documento' + (' · lote SINISTRO/SUCATA (desconto 35%)' if sinistro else ''))
            if f: ESTIM[k] = f
            try: bt_fipe.save()
            except Exception: pass
            json.dump(ESTIM, open(CE + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(CE + '.tmp', CE)
        except Exception:
            time.sleep(5)

# ---- reprise: histórico de lances de cada lote (o site guarda os últimos 5, com horário) ----
reprise = {}   # leilao -> {'lances': {lote: [[ts, valor], ...]}, 'feitos': n, 'total': n, 'pronto': bool}
def lances_lote(lid, n):
    r = pegar(f'{BASE}ListarLancesLote?leilaoId={lid}&loteNumero={n}', True)
    out = []
    for v, dt in re.findall(r'<td>\s*R\$ ([\d.,]+)\s*</td>\s*<td>\s*(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)\s*</td>', r):
        out.append([datetime.strptime(dt, '%d/%m/%Y %H:%M:%S').timestamp(), float(v.replace('.', '').replace(',', '.'))])
    return sorted(out)

def montar_reprise(lid):
    arq = os.path.join(D, f'reprise_{lid}.json')
    rp = reprise[lid]
    if os.path.exists(arq):
        rp['lances'] = {int(k): v for k, v in json.load(open(arq, encoding='utf-8')).items()}
    lotes = sorted(base.get(lid, (0, {}))[1]) or sorted(estado.get(lid, {}).get('lotes', {}))
    rp['total'] = len(lotes)
    for n in lotes:
        if n in rp['lances']: rp['feitos'] += 1; continue
        try: rp['lances'][n] = lances_lote(lid, n)
        except Exception as e:
            rp['erro'] = str(e)
            if '403' in str(e) or '429' in str(e): break
        rp['feitos'] += 1
        time.sleep(1.5)   # devagar: não queremos outro bloqueio
    json.dump(rp['lances'], open(arq, 'w', encoding='utf-8'))
    rp['pronto'] = True

def transcricao_salva():
    out = []
    pasta = os.path.join(D, 'gravacoes')
    if not os.path.isdir(pasta): return out
    for dia in sorted(os.listdir(pasta)):
        f = os.path.join(pasta, dia, 'transcricao.jsonl')
        if os.path.exists(f):
            for linha in open(f, encoding='utf-8'):
                try: j = json.loads(linha); vs = valores_falados(j['txt']); out.append([j['fim'], j['txt'], j.get('lote'), vs[-1] if vs else None])
                except Exception: pass
    return out[-3000:]

_ultimo = {'id': None, 'quando': 0}
def vod_ultimo():
    if time.time() - _ultimo['quando'] > 600:
        try: _ultimo.update(id=transcricao.ultima_transmissao(), quando=time.time())
        except Exception: pass
    return _ultimo['id']

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=D, **k)
    def log_message(self, *a): pass
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/api/estado':
            lid = parse_qs(u.query).get('leilao', ['8204'])[0]
            if lid.isdigit() and len(lid) <= 6: quero[lid] = time.time()
            with trava:
                st = estado.get(lid, {'lotes': {}, 'atualizado': None, 'erro': 'carregando...'})
                # o lote falado no áudio vale na hora, mas só se existir neste leilão
                tr = transcricao.foto()
                if tr['lote'] in st['lotes'] and (tr['lote_ts'] or 0) > time.time() - 300: audio_valido[lid] = (tr['lote'], tr['lote_ts'])
                a = audio_valido.get(lid); lote_audio = a[0] if a and a[1] > time.time() - 300 else None
                lotes = []
                for n, l in sorted(st['lotes'].items()):
                    f = FAIXAS['lotes'].get(f'F{lid}-{n}') or ESTIM.get(f'F{lid}-{n}')
                    if f and f'F{lid}-{n}' in ESTUDO: f = dict(f, **ESTUDO[f'F{lid}-{n}'])
                    lotes.append(dict(l, faixa=f, pelo_audio=(n == lote_audio)))
                body = json.dumps({'leilao': lid, 'atualizado': st.get('atualizado'), 'erro': st.get('erro'), 'intervalo': INTERVALO, 'agora': time.time(),
                                   'comissao': FAIXAS['comissao'], 'lotes': lotes, 'audio': tr, 'lote_audio': lote_audio}, ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Cache-Control', 'no-store')
            self.end_headers(); self.wfile.write(body); return
        if u.path == '/api/posicao':
            # o painel avisa em que momento da live o vídeo está (quando o usuário voltou o vídeo) -> a transcrição acompanha
            ts = parse_qs(u.query).get('ts', [''])[0]
            try: transcricao.posicao.update(ts=float(ts), quando=time.time(), video=parse_qs(u.query).get('video', [None])[0])
            except ValueError: transcricao.posicao.clear()
            tr = transcricao.foto(rep=True)
            body = json.dumps({'linhas': tr['linhas_rep']}, ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Cache-Control', 'no-store')
            self.end_headers(); self.wfile.write(body); return
        if u.path == '/api/quadro':
            # o que está escrito na imagem do vídeo naquele ponto (lote, lance, fase) — o painel segue o vídeo
            q = parse_qs(u.query)
            try: d = quadro.ler(q.get('video', [''])[0], float(q.get('t', ['0'])[0]))
            except Exception as e: d = {'erro': str(e)[:200]}
            body = json.dumps(d, ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Cache-Control', 'no-store')
            self.end_headers(); self.wfile.write(body); return
        if u.path == '/api/vod':
            # última transmissão do canal (para reprise depois que a live acaba) — só os dados, nada é baixado
            vid_id = parse_qs(u.query).get('video', [''])[0] or vod_ultimo()
            try: d = vod.publico(vid_id) if vid_id else {}
            except Exception as e: d = {'erro': str(e)[:200]}
            body = json.dumps({'video': vid_id, **d}, ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Cache-Control', 'no-store')
            self.end_headers(); self.wfile.write(body); return
        if u.path == '/api/reprise':
            lid = parse_qs(u.query).get('leilao', ['8204'])[0]
            if lid not in reprise and lid.isdigit():
                reprise[lid] = {'lances': {}, 'feitos': 0, 'total': 0, 'pronto': False}
                threading.Thread(target=montar_reprise, args=(lid,), daemon=True).start()
            rp = reprise.get(lid, {})
            body = json.dumps({'lances': rp.get('lances', {}), 'feitos': rp.get('feitos', 0), 'total': rp.get('total', 0),
                               'pronto': rp.get('pronto', False), 'erro': rp.get('erro'), 'falas': transcricao_salva()}, ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Cache-Control', 'no-store')
            self.end_headers(); self.wfile.write(body); return
        if u.path.startswith('/hls/'):
            try:
                if u.path == '/hls/master.m3u8': body, tipo = hls_proxy.master(), 'application/vnd.apple.mpegurl'
                elif u.path in ('/hls/v.m3u8', '/hls/a.m3u8'): body, tipo = hls_proxy.playlist(u.path[5]), 'application/vnd.apple.mpegurl'
                elif u.path == '/hls/seg': body, tipo = hls_proxy.segmento(parse_qs(u.query)['u'][0]), 'video/mp2t'
                else: body = None
                if body is None: self.send_error(404); return
                if isinstance(body, str): body = body.encode()
                self.send_response(200); self.send_header('Content-Type', tipo); self.send_header('Cache-Control', 'no-store')
                self.end_headers(); self.wfile.write(body)
            except Exception as e:
                try: self.send_error(502, str(e)[:100])
                except Exception: pass
            return
        if u.path == '/': self.path = '/index.html'
        return super().do_GET()

if __name__ == '__main__':
    threading.Thread(target=ciclo, daemon=True).start()
    threading.Thread(target=trabalhador_est, daemon=True).start()
    transcricao.iniciar(VIDEO)
    print(f'Painel em http://localhost:{PORTA}/?leilao=8204', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
