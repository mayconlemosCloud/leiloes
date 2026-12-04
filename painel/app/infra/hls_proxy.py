"""Repassa o sinal HLS da live do YouTube para o navegador (o YouTube não libera CORS) e entrega o
último pedaço de vídeo para o OCR ler a tela ao vivo. Cada pedaço tem o horário real (PROGRAM-DATE-TIME).
"""
import re, threading, time, urllib.parse, urllib.request
from datetime import datetime
from . import youtube

_cache = {'video': None, 'quando': 0, 'v': None, 'a': None, 'res': None}
_trava = threading.Lock()
UA = {'User-Agent': 'Mozilla/5.0'}
video_atual = None          # id da live que está tocando (o caso de uso AbrirVideo define)

def _formatos(video):
    fs = youtube.extrair(video)['formats']
    vid = [f for f in fs if f.get('protocol', '').startswith('m3u8') and f.get('height') and f['height'] <= 480]
    aud = [f for f in fs if f.get('protocol', '').startswith('m3u8') and not f.get('height') and f['format_id'] in ('234', '233')]
    v = max(vid, key=lambda f: f['height']) if vid else None
    a = (sorted(aud, key=lambda f: f['format_id'])[-1]) if aud else None
    return v and v['url'], a and a['url'], v and f"{v.get('width', 854)}x{v['height']}"

def urls():
    video = video_atual
    if not video: return None
    with _trava:
        if _cache['video'] != video or time.time() - _cache['quando'] > 1200:
            v, a, res = _formatos(video)
            _cache.update(video=video, quando=time.time(), v=v, a=a, res=res)
        return dict(_cache)

def invalidar(): _cache['quando'] = 0

def master():
    c = urls()
    if not c or not c['v']: return None
    linhas = ['#EXTM3U']
    if c['a']:
        linhas.append('#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="aud",NAME="audio",DEFAULT=YES,AUTOSELECT=YES,URI="/hls/a.m3u8"')
    linhas.append(f'#EXT-X-STREAM-INF:BANDWIDTH=1200000,RESOLUTION={c["res"]}' + (',AUDIO="aud"' if c['a'] else ''))
    linhas.append('/hls/v.m3u8')
    return '\n'.join(linhas) + '\n'

def _baixar_playlist(qual):
    c = urls()
    if not c or not c[qual]: return None
    try:
        return urllib.request.urlopen(urllib.request.Request(c[qual], headers=UA), timeout=10).read().decode()
    except Exception:
        invalidar(); raise

def playlist(qual):
    txt = _baixar_playlist(qual)
    if txt is None: return None
    def troca(m):
        u = m.group(0)
        return '/hls/seg?u=' + urllib.parse.quote(u, safe='') if u.startswith('http') else u
    return re.sub(r'^https?://\S+$', troca, txt, flags=re.M)

def segmentos(txt):
    """playlist m3u8 -> [(seq, inicio_real, duracao, url)]."""
    m = re.search(r'#EXT-X-MEDIA-SEQUENCE:(\d+)', txt)
    seq = int(m.group(1)) if m else 0
    out, pdt, dur = [], None, 5.0
    for linha in txt.splitlines():
        if linha.startswith('#EXT-X-PROGRAM-DATE-TIME:'):
            pdt = datetime.fromisoformat(linha.split(':', 1)[1].replace('Z', '+00:00')).timestamp()
        elif linha.startswith('#EXTINF:'): dur = float(linha[8:].split(',')[0])
        elif linha and not linha.startswith('#'):
            out.append((seq, pdt, dur, linha)); seq += 1; pdt = pdt + dur if pdt else None
    return out

def segmento(u):
    host = urllib.parse.urlparse(u).hostname or ''
    if not host.endswith('.googlevideo.com'): raise ValueError('host não permitido')
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()

def pedaco_video(ts=None):
    """(bytes do pedaço .ts, segundos dentro do pedaço, horário real do quadro). ts=None -> o mais recente (fim do último pedaço)."""
    txt = _baixar_playlist('v')
    if not txt: return None
    segs = [s for s in segmentos(txt) if s[1]]
    if not segs: return None
    if ts is None: alvo = segs[-1]; dentro = max(0, alvo[2] - 0.3)
    else:
        alvo = next((s for s in segs if s[1] <= ts < s[1] + s[2]), None)
        if not alvo: return None
        dentro = ts - alvo[1]
    from .quadro import baixar
    dados = baixar(('live', alvo[0]), alvo[3])
    return dados, dentro, alvo[1] + dentro
