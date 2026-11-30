"""Pega 1 quadro do vídeo e lê com o OCR do próprio Windows (winocr) — adaptador da porta LeitorTela.
Gravação do YouTube (pedaços ou arquivo inteiro) ou último pedaço do HLS da live. As regras sobre o texto ficam em dominio/tela.py.
"""
import asyncio, io, os, subprocess, tempfile, threading, urllib.request
from collections import OrderedDict
from ..dominio import tela
from . import youtube, hls_proxy

UA = {'User-Agent': 'Mozilla/5.0'}
_frags, _trava = OrderedDict(), threading.Lock()

class SemVideo(Exception):
    """não deu para pegar o quadro (link expirou, formato do vídeo mudou, rede)."""

# ---------------- OCR ----------------
def _ocr(img):
    import winocr
    async def run():
        out = {}
        for nome, caixa in tela.REGIOES.items():
            c = img.crop(caixa); c = c.resize((c.width * 3, c.height * 3))
            out[nome] = (await winocr.recognize_pil(c, 'pt-BR')).text
        return out
    return asyncio.run(run())

def ler_png(png):
    """bytes PNG/JPG de um quadro -> {'lote','lance','fase','titulo'}."""
    from PIL import Image
    img = Image.open(io.BytesIO(png)).convert('RGB')
    if img.size != tela.TAMANHO: img = img.resize(tela.TAMANHO)
    return tela.interpretar(_ocr(img))

# ---------------- pegar o quadro ----------------
def _ffmpeg_png(args, entrada=None, timeout=25):
    r = subprocess.run(['ffmpeg', '-loglevel', 'quiet'] + args + ['-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'],
                       input=entrada, capture_output=True, timeout=timeout)
    return r.stdout

def baixar(chave, url):
    with _trava:
        if chave in _frags: _frags.move_to_end(chave); return _frags[chave]
    b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read()
    with _trava:
        _frags[chave] = b
        while len(_frags) > 30: _frags.popitem(last=False)
    return b

def png_de_mp4(dados, dentro):
    fd, arq = tempfile.mkstemp(suffix='.mp4'); os.write(fd, dados); os.close(fd)   # mp4 precisa ser arquivo (o ffmpeg procura o índice)
    try: return _ffmpeg_png(['-ss', f'{max(0, dentro):.2f}', '-i', arq])
    finally:
        try: os.remove(arq)
        except OSError: pass

def png_de_ts(dados, dentro):
    """pedaço .ts do HLS (live) -> quadro no ponto `dentro` (segundos desde o início do pedaço)."""
    return _ffmpeg_png(['-i', 'pipe:0', '-ss', f'{max(0, dentro):.2f}'], entrada=dados)

def png_vod(c, t):
    """c = youtube.info(video). Funciona nos dois formatos da gravação:
    logo após a live: pedaços (vfrags) · depois de processada: arquivo inteiro (vurl, o ffmpeg pede só o trecho)."""
    if c.get('vfrags'):
        dur = c.get('vdur_frag') or 5.0
        k = max(0, min(len(c['vfrags']) - 1, int(t // dur)))
        return png_de_mp4(baixar((c['video'], 'v', k), c['vfrags'][k]), t - k * dur)
    if c.get('vurl'):
        return _ffmpeg_png(['-ss', f'{max(0, t):.2f}', '-i', c['vurl']])
    raise SemVideo('a gravação ainda não tem vídeo disponível')


class LeitorTelaWindows:
    """porta LeitorTela. `info` e `png_vod` podem ser trocados (testes)."""
    def __init__(self, info=youtube.info, png=png_vod, ler=ler_png):
        self.info, self.png, self.ler = info, png, ler

    def ler_gravacao(self, video, t, titulos=None):
        """t = segundos do vídeo. Devolve {'lote','lance','fase','titulo'} ou {'erro'}; nunca levanta exceção."""
        try:
            c = self.info(video)
            png = self.png(c, t)
            if not png:
                # nada saiu: link expirado ou o YouTube trocou o formato da gravação -> renova e tenta 1 vez
                c = self.info(video, renovar=True)
                png = self.png(c, t)
            if not png: return {'erro': 'não consegui ler a imagem do vídeo agora'}
            return tela.conferir(self.ler(png), titulos)
        except SemVideo as e:
            return {'erro': str(e)}
        except Exception as e:
            return {'erro': f'falha lendo o vídeo: {str(e)[:120]}'}

    def ler_live(self, titulos=None):
        """último quadro da live que está tocando. -> (leitura, horário real do quadro)."""
        p = hls_proxy.pedaco_video()
        if not p: return {'erro': 'live sem vídeo agora'}, None
        dados, dentro, quando = p
        png = png_de_ts(dados, dentro)
        if not png: return {'erro': 'não consegui ler a imagem da live agora'}, quando
        return tela.conferir(self.ler(png), titulos), quando
