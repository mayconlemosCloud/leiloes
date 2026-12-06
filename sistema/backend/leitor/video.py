"""Pega 1 quadro do vídeo do YouTube (live ou gravação) sem baixar o vídeo inteiro: yt-dlp acha os
endereços, ffmpeg tira o quadro. Precisa de yt-dlp, Node (o yt-dlp usa) e ffmpeg instalados."""

import re
import subprocess
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime

UA = {'User-Agent': 'Mozilla/5.0'}
RENOVAR_S = 1200  # os endereços do YouTube expiram; renova a cada 20 min ou quando falha


class SemVideo(Exception):
    """não deu para pegar o quadro (link expirou, live acabou, rede)."""


def codigo_video(link: str) -> str:
    """link do YouTube (watch, youtu.be, live, embed, shorts) ou o próprio código -> código de 11 letras."""
    if re.fullmatch(r'[\w-]{11}', link or ''):
        return link
    u = urllib.parse.urlparse(link or '')
    if u.hostname == 'youtu.be':
        return u.path.strip('/')[:11]
    q = urllib.parse.parse_qs(u.query).get('v')
    if q:
        return q[0]
    m = re.match(r'^/(?:live|embed|shorts)/([\w-]{11})', u.path)
    if m:
        return m.group(1)
    raise SemVideo(f'não reconheci o link do YouTube: {link}')


def _extrair(video: str) -> dict:
    import yt_dlp

    opc = {'quiet': True, 'no_warnings': True, 'noplaylist': True, 'js_runtimes': {'node': {}}}
    with yt_dlp.YoutubeDL(opc) as y:
        return y.extract_info(f'https://www.youtube.com/watch?v={video}', download=False)


def _quadro(args: list[str], entrada: bytes | None = None) -> bytes:
    r = subprocess.run(
        ['ffmpeg', '-loglevel', 'quiet', *args, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'],
        input=entrada,
        capture_output=True,
        timeout=25,
    )
    return r.stdout


def _baixar(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
        return r.read()


class Video:
    def __init__(self, link: str) -> None:
        self.video = codigo_video(link)
        self._info: dict | None = None
        self._quando = 0.0

    def info(self, renovar: bool = False) -> dict:
        if self._info is None or renovar or time.time() - self._quando > RENOVAR_S:
            self._info = _extrair(self.video)
            self._quando = time.time()
        return self._info

    @property
    def ao_vivo(self) -> bool:
        return self.info().get('live_status') == 'is_live'

    @property
    def duracao(self) -> float:
        return float(self.info().get('duration') or 0)

    # ---------- live: sempre o último pedaço ----------
    def _playlist_live(self) -> str:
        fs = self.info()['formats']
        vid = [
            f
            for f in fs
            if f.get('protocol', '').startswith('m3u8') and (f.get('height') or 0) and f['height'] <= 480
        ]
        if not vid:
            raise SemVideo('a live não tem vídeo agora')
        url = max(vid, key=lambda f: f['height'])['url']
        try:
            return _baixar(url).decode()
        except Exception:
            self.info(renovar=True)
            raise

    def quadro_live(self) -> tuple[bytes, datetime]:
        """o quadro MAIS NOVO da live e o horário real dele. Não guarda fila: cada volta pega o último."""
        segs = segmentos(self._playlist_live())
        if not segs:
            raise SemVideo('a live ainda não mandou pedaços')
        _, inicio, dur, url = segs[-1]
        dentro = max(0.0, dur - 0.3)
        png = _quadro(['-i', 'pipe:0', '-ss', f'{dentro:.2f}'], entrada=_baixar(url))
        if not png:
            raise SemVideo('não consegui tirar o quadro da live')
        quando = datetime.fromtimestamp(inicio + dentro, UTC) if inicio else datetime.now(UTC)
        return png, quando

    # ---------- gravação: o quadro do segundo t ----------
    def quadro_gravacao(self, t: float) -> bytes:
        for tentativa in range(2):
            i = self.info(renovar=tentativa > 0)
            fs = i.get('formats') or []
            inteiro = next(
                (
                    f['url']
                    for fid in ('135', '298', '136', '134')
                    for f in fs
                    if f.get('format_id') == fid and f.get('protocol') == 'https' and not f.get('fragments')
                ),
                None,
            )
            if inteiro:  # ffmpeg pede só o trecho (HTTP com Range)
                png = _quadro(['-ss', f'{max(0.0, t):.2f}', '-i', inteiro])
                if png:
                    return png
        raise SemVideo('não consegui tirar o quadro da gravação')


def segmentos(txt: str) -> list[tuple[int, float | None, float, str]]:
    """playlist m3u8 da live -> [(seq, inicio_real, duracao, url)]."""
    m = re.search(r'#EXT-X-MEDIA-SEQUENCE:(\d+)', txt)
    seq = int(m.group(1)) if m else 0
    out: list[tuple[int, float | None, float, str]] = []
    pdt: float | None = None
    dur = 5.0
    for linha in txt.splitlines():
        if linha.startswith('#EXT-X-PROGRAM-DATE-TIME:'):
            pdt = datetime.fromisoformat(linha.split(':', 1)[1].replace('Z', '+00:00')).timestamp()
        elif linha.startswith('#EXTINF:'):
            dur = float(linha[8:].split(',')[0])
        elif linha and not linha.startswith('#'):
            out.append((seq, pdt, dur, linha))
            seq += 1
            pdt = pdt + dur if pdt else None
    return out
