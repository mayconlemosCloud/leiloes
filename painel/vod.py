"""Gravação do leilão no YouTube (depois que a live acaba) — NADA é baixado inteiro.
O vídeo toca no player do YouTube; para a transcrição, buscamos só o pedaço de áudio (5 s) do ponto que está sendo visto.
Horário real de um ponto do vídeo = inicio + segundos do vídeo (inicio = hora em que a live começou).
"""
import threading, time

_cache, _trava = {}, threading.Lock()

def info(video):
    """{'inicio', 'duracao', 'titulo', 'dur_frag', 'frags': [url...]} — renovado a cada 20 min (as URLs expiram)."""
    with _trava:
        c = _cache.get(video)
        if c and time.time() - c['quando'] < 1200: return c
        import yt_dlp, transcricao
        with yt_dlp.YoutubeDL(dict(transcricao.OPC, noplaylist=True)) as y:
            i = y.extract_info(f'https://www.youtube.com/watch?v={video}', download=False)
        aud = [f for f in i['formats'] if f['format_id'] in ('140', '139') and f.get('fragments')]
        frags = [x['url'] for x in sorted(aud, key=lambda f: f['format_id'])[-1]['fragments']] if aud else []
        dur = i.get('duration') or 0
        # depois de processada, a gravação vira arquivo inteiro (https com acesso por posição): guardamos esses links também
        inteiro = lambda ids: next((f['url'] for fid in ids for f in i['formats'] if f['format_id'] == fid and f.get('protocol') == 'https'), None)
        vurl, aurl = inteiro(('135', '298', '136', '134')), inteiro(('140', '139'))
        vid = [f for f in i['formats'] if f['format_id'] in ('135', '134', '133') and f.get('fragments')]
        vfr = [x['url'] for x in sorted(vid, key=lambda f: f['format_id'])[-1]['fragments']] if vid else []
        c = dict(quando=time.time(), video=video, inicio=i.get('release_timestamp') or i.get('timestamp'), duracao=dur,
                 titulo=i.get('title'), frags=frags, dur_frag=(dur / len(frags)) if frags else 5.0, live=i.get('live_status'),
                 vfrags=vfr, vdur_frag=(dur / len(vfr)) if vfr else 5.0, vurl=vurl, aurl=aurl)
        _cache[video] = c
        return c

def publico(video):
    c = info(video)
    return {k: c[k] for k in ('video', 'inicio', 'duracao', 'titulo', 'live')}
