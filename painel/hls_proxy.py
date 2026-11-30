"""Repassa o sinal HLS da live do YouTube para o navegador (o YouTube não libera CORS).
Assim o painel toca o vídeo com atraso baixo (hls.js) e sabe o horário real de cada pedaço (PROGRAM-DATE-TIME).
"""
import re, threading, time, urllib.parse, urllib.request
import transcricao

_cache = {'video': None, 'quando': 0, 'v': None, 'a': None, 'res': None}
_trava = threading.Lock()
UA = {'User-Agent': 'Mozilla/5.0'}

def _formatos(video):
    import yt_dlp
    with yt_dlp.YoutubeDL(dict(transcricao.OPC, noplaylist=True)) as y:
        info = y.extract_info(f'https://www.youtube.com/watch?v={video}', download=False)
    fs = info['formats']
    vid = [f for f in fs if f.get('protocol', '').startswith('m3u8') and f.get('height') and f['height'] <= 480]
    aud = [f for f in fs if f.get('protocol', '').startswith('m3u8') and not f.get('height') and f['format_id'] in ('234', '233')]
    v = max(vid, key=lambda f: f['height']) if vid else None
    a = (sorted(aud, key=lambda f: f['format_id'])[-1]) if aud else None
    return v and v['url'], a and a['url'], v and f"{v.get('width', 854)}x{v['height']}"

def urls():
    video = transcricao.foto().get('video')
    if not video or video == 'auto': return None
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

def playlist(qual):
    c = urls()
    if not c or not c[qual]: return None
    try:
        txt = urllib.request.urlopen(urllib.request.Request(c[qual], headers=UA), timeout=10).read().decode()
    except Exception:
        invalidar(); raise
    def troca(m):
        u = m.group(0)
        return '/hls/seg?u=' + urllib.parse.quote(u, safe='') if u.startswith('http') else u
    return re.sub(r'^https?://\S+$', troca, txt, flags=re.M)

def segmento(u):
    host = urllib.parse.urlparse(u).hostname or ''
    if not host.endswith('.googlevideo.com'): raise ValueError('host não permitido')
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()
