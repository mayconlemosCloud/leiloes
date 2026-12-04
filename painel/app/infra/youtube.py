"""Vídeo do leilão no YouTube (adaptador da porta FonteVideo) via yt-dlp — NADA é baixado inteiro.
Gravação: o formato muda — logo após a live vem em pedaços (`frags`/`vfrags`); depois de processada vira arquivo inteiro (`vurl`/`aurl`).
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

def canal_live(canal, so_ao_vivo=True):
    """id da transmissão do canal: a que está AO VIVO agora (ou a mais recente, se so_ao_vivo=False)."""
    import yt_dlp
    with yt_dlp.YoutubeDL(dict(OPC, extract_flat=True, playlistend=5)) as y:
        for e in y.extract_info(canal, download=False).get('entries', []):
            if e.get('live_status') == 'is_live' or (not so_ao_vivo and e.get('live_status') in ('was_live', 'post_live')): return e['id']
    return None


class YouTube:
    """porta FonteVideo."""
    def __init__(self, canal):
        self.canal = canal
        self._status = {}          # video -> (quando, ao_vivo): status da live guardado 60 s (yt-dlp é lento)

    def resumo(self, video):
        i = extrair(video)
        ao_vivo = i.get('live_status') == 'is_live'
        self._status[video] = (time.time(), ao_vivo)
        return dict(video=video, titulo=i.get('title'), canal=i.get('channel') or i.get('uploader'), duracao=i.get('duration'),
                    ao_vivo=ao_vivo, miniatura=f'https://i.ytimg.com/vi/{video}/mqdefault.jpg')

    def ao_vivo(self, video):
        q = self._status.get(video)
        if q and time.time() - q[0] < 60: return q[1]
        v = extrair(video).get('live_status') == 'is_live'
        self._status[video] = (time.time(), v)
        return v

    def gravacao(self, video):
        c = info(video)
        return {k: c[k] for k in ('video', 'inicio', 'duracao', 'titulo', 'live', 'formato')}

    def live_agora(self):
        return canal_live(self.canal)
