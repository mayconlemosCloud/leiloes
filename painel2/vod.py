"""Gravação do leilão no YouTube (depois que a live acaba) — NADA é baixado inteiro.
O formato muda: logo após a live vem em pedaços (`frags`/`vfrags`); depois de processada vira arquivo inteiro (`vurl`/`aurl`).
Horário real de um ponto do vídeo = inicio + segundos do vídeo.
"""
import threading, time

_cache, _trava = {}, threading.Lock()
OPC = {'quiet': True, 'no_warnings': True, 'js_runtimes': {'node': {}}}

def extrair(video):
    import yt_dlp
    with yt_dlp.YoutubeDL(dict(OPC, noplaylist=True)) as y:
        return y.extract_info(f'https://www.youtube.com/watch?v={video}', download=False)

def montar(video, i):
    """converte a resposta do yt-dlp no que o painel usa (separado para poder testar os dois formatos)."""
    fs = i.get('formats') or []
    dur = i.get('duration') or 0
    aud = [f for f in fs if f.get('format_id') in ('140', '139') and f.get('fragments')]
    frags = [x['url'] for x in sorted(aud, key=lambda f: f['format_id'])[-1]['fragments']] if aud else []
    inteiro = lambda ids: next((f['url'] for fid in ids for f in fs if f.get('format_id') == fid and f.get('protocol') == 'https' and not f.get('fragments')), None)
    vurl, aurl = inteiro(('135', '298', '136', '134')), inteiro(('140', '139'))
    vid = [f for f in fs if f.get('format_id') in ('135', '134', '133') and f.get('fragments')]
    vfr = [x['url'] for x in sorted(vid, key=lambda f: f['format_id'])[-1]['fragments']] if vid else []
    return dict(quando=time.time(), video=video, inicio=i.get('release_timestamp') or i.get('timestamp'), duracao=dur,
                titulo=i.get('title'), frags=frags, dur_frag=(dur / len(frags)) if frags else 5.0, live=i.get('live_status'),
                vfrags=vfr, vdur_frag=(dur / len(vfr)) if vfr else 5.0, vurl=vurl, aurl=aurl,
                formato='pedaços' if vfr else 'arquivo inteiro' if vurl else 'sem vídeo')

def info(video, renovar=False):
    """renovado a cada 20 min (as URLs expiram) ou quando pedido (falhou ao ler / formato mudou)."""
    with _trava:
        c = _cache.get(video)
        if c and not renovar and time.time() - c['quando'] < 1200: return c
        if c and renovar and time.time() - c['quando'] < 20: return c      # não martela o YouTube
        c = montar(video, extrair(video))
        _cache[video] = c
        return c

def publico(video):
    c = info(video)
    return {k: c[k] for k in ('video', 'inicio', 'duracao', 'titulo', 'live', 'formato')}
