"""Lê o que está NA IMAGEM do vídeo do leilão (lote, lance atual, fase, carro) — o painel segue o vídeo.
Pega só o pedacinho de vídeo (5 s) do ponto pedido direto do YouTube, extrai 1 quadro e lê com o OCR do próprio Windows.
Sem IA de texto, sem custo. Layout da tela da Freitas (854x480): faixa de cima com "Lote / Lance Atual", caixa da fase
("DOU-LHE UMA"), caixa do último lance e a linha com o nome do carro.
"""
import asyncio, io, re, subprocess, threading, urllib.request
from collections import OrderedDict

REGIOES = {'topo': (40, 58, 770, 95), 'fase': (650, 105, 810, 138), 'caixa': (575, 145, 810, 200), 'titulo': (45, 395, 810, 418)}
_frags = OrderedDict()            # (video, k) -> bytes do pedaço de vídeo
_lidos = OrderedDict()            # (video, k, décimo) -> resultado
_trava = threading.Lock()

def _ocr(img):
    import winocr
    async def run():
        out = {}
        for nome, caixa in REGIOES.items():
            c = img.crop(caixa); c = c.resize((c.width * 3, c.height * 3))
            out[nome] = (await winocr.recognize_pil(c, 'pt-BR')).text
        return out
    return asyncio.run(run())

def _valor(txt):
    m = re.findall(r'R\s?\$\s?([\d.]+,\d\d)', txt or '')
    return float(m[-1].replace('.', '').replace(',', '.')) if m else None

def interpretar(t):
    topo = t.get('topo', '')
    m = re.search(r'lote\D{0,6}(\d{3})', topo, re.I) or re.match(r'\D{0,8}(\d{3})\b', topo)
    lote = int(m.group(1)) if m else None
    lance = _valor(t.get('caixa')) or _valor(re.split(r'Incr', topo)[0])
    fase = re.sub(r'\s+', ' ', (t.get('fase') or '')).strip().upper()
    hora = re.search(r'(\d\d:\d\d:\d\d)', t.get('caixa') or '')
    return dict(lote=lote, lance=lance, fase=fase, titulo=(t.get('titulo') or '').strip(), hora_lance=hora.group(1) if hora else None)

def _frag(video, k, urls):
    with _trava:
        if (video, k) in _frags: _frags.move_to_end((video, k)); return _frags[(video, k)]
    b = urllib.request.urlopen(urllib.request.Request(urls[k], headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read()
    with _trava:
        _frags[(video, k)] = b
        while len(_frags) > 40: _frags.popitem(last=False)
    return b

def _quadro_de_pedaco(video, c, t):
    urls, dur = c['vfrags'], c.get('vdur_frag') or 5.0
    k = max(0, min(len(urls) - 1, int(t // dur))); dentro = max(0.0, t - k * dur)
    b = _frag(video, k, urls)
    import os, tempfile
    fd, arq = tempfile.mkstemp(suffix='.mp4'); os.write(fd, b); os.close(fd)   # mp4 precisa ser arquivo (o ffmpeg procura o índice)
    try:
        return subprocess.run(['ffmpeg', '-loglevel', 'quiet', '-ss', f'{dentro:.2f}', '-i', arq, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'],
                              capture_output=True, timeout=20).stdout
    finally:
        try: os.remove(arq)
        except OSError: pass

def _quadro_de_arquivo(c, t):
    # o ffmpeg pula direto para o ponto pedido no arquivo do YouTube (pede só os bytes daquele trecho)
    return subprocess.run(['ffmpeg', '-loglevel', 'quiet', '-ss', f'{max(0, t):.2f}', '-i', c['vurl'], '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'],
                          capture_output=True, timeout=25).stdout

def ler(video, t):
    """t = segundos do vídeo. Devolve {'lote','lance','fase','titulo','hora_lance'}."""
    import vod
    from PIL import Image
    c = vod.info(video)
    if not c.get('vfrags') and not c.get('vurl'): return {'erro': 'sem vídeo'}
    chave = (video, round(t * 2))   # um quadro a cada 0,5 s
    with _trava:
        if chave in _lidos: return _lidos[chave]
    try:
        png = _quadro_de_pedaco(video, c, t) if c.get('vfrags') else _quadro_de_arquivo(c, t)
    except Exception:
        png = None
    if not png:
        c['quando'] = 0          # link pode ter expirado ou o formato mudou: renova na próxima
        return {'erro': 'não consegui ler a imagem do vídeo agora'}
    img = Image.open(io.BytesIO(png)).convert('RGB')
    if img.size != (854, 480): img = img.resize((854, 480))
    res = interpretar(_ocr(img)); res['t'] = t
    with _trava:
        _lidos[chave] = res
        while len(_lidos) > 3000: _lidos.popitem(last=False)
    return res
