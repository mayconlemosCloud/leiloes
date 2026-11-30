"""Lê o que está NA IMAGEM do vídeo do leilão (lote, lance atual, fase, carro) — O VÍDEO MANDA.
Pega 1 quadro do ponto pedido (gravação do YouTube ou último pedaço do HLS da live) e lê com o OCR do próprio Windows.
Layout da tela da Freitas (854x480): faixa de cima com "Lote / Lance Atual", caixa da fase ("DOU-LHE UMA"),
caixa do último lance e a linha com o nome do carro.
"""
import asyncio, difflib, io, os, re, subprocess, tempfile, threading, urllib.request
from collections import OrderedDict

REGIOES = {'topo': (40, 58, 770, 95), 'fase': (650, 105, 810, 138), 'caixa': (575, 145, 810, 200), 'titulo': (45, 395, 810, 418)}
UA = {'User-Agent': 'Mozilla/5.0'}
_frags, _trava = OrderedDict(), threading.Lock()

class SemVideo(Exception):
    """não deu para pegar o quadro (link expirou, formato do vídeo mudou, rede)."""

# ---------------- OCR ----------------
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
    m = re.findall(r'R\s?[$S5]\s?([\d.]+,\d\d)', txt or '')     # o OCR às vezes lê "R$" como "RS"
    return float(m[-1].replace('.', '').replace(',', '.')) if m else None

def normaliza_fase(f):
    f = re.sub(r'\s+', ' ', (f or '')).strip().upper()
    f = re.sub(r'DOU\s*-?\s*LHE\s*', 'DOU-LHE ', f)
    for chave in ('DOU-LHE UMA', 'DOU-LHE DUAS', 'HOMOLOGANDO', 'VENDIDO', 'CONDICIONAL', 'SEM LICITANTE', 'REPASSE', 'RETIRADO', 'EM PREG'):
        if chave in f: return 'EM PREGÃO' if chave == 'EM PREG' else chave
    return f

def interpretar(t):
    topo = t.get('topo', '')
    m = re.search(r'lote\D{0,6}(\d{3})', topo, re.I) or re.match(r'\D{0,8}(\d{3})\b', topo)
    lote = int(m.group(1)) if m else None
    caixa = t.get('caixa') or ''
    inicial = None
    if re.search(r'inicial', caixa, re.I):      # "Confirme o Lance Inicial R$ 39.000": ninguém deu lance ainda
        inicial, lance = _valor(caixa), None
    else:
        lance = _valor(caixa) or _valor(re.split(r'Incr', topo)[0]) or None     # "Lance Atual R$ 0,00" = sem lance
    hora = re.search(r'(\d\d:\d\d:\d\d)', caixa)
    return dict(lote=lote or None, lance=lance, inicial=inicial, fase=normaliza_fase(t.get('fase')), titulo=(t.get('titulo') or '').strip(),
                hora_lance=hora.group(1) if hora else None)

def ler_png(png):
    """bytes PNG/JPG de um quadro -> {'lote','lance','fase','titulo'}."""
    from PIL import Image
    img = Image.open(io.BytesIO(png)).convert('RGB')
    if img.size != (854, 480): img = img.resize((854, 480))
    return interpretar(_ocr(img))

# ---------------- conferência com a lista de lotes ----------------
def _limpa(s):
    s = (s or '').upper().split(',')[0]
    return re.sub(r'[^A-Z0-9]', '', s.replace('O', '0').replace('I', '1'))

def lote_pelo_titulo(titulo, titulos):
    """carro escrito na tela -> nº do lote (só se o nome bater bem com UM lote)."""
    alvo = _limpa(titulo)
    if len(alvo) < 6: return None
    notas = sorted(((difflib.SequenceMatcher(None, alvo, _limpa(t)).ratio(), n) for n, t in titulos.items()), reverse=True)
    if notas and notas[0][0] >= 0.8 and (len(notas) == 1 or notas[0][0] - notas[1][0] >= 0.06): return notas[0][1]
    return None

def conferir(res, titulos):
    """o número lido precisa existir no leilão; sem número, tenta pelo nome do carro. Nunca chuta."""
    if res.get('erro') or not titulos: return res
    if res.get('lote') not in titulos:
        res['lote_lido'] = res.get('lote')
        res['lote'] = lote_pelo_titulo(res.get('titulo'), titulos)
        if res['lote']: res['pelo_titulo'] = True
    return res

# ---------------- pegar o quadro ----------------
def _ffmpeg_png(args, entrada=None, timeout=25):
    r = subprocess.run(['ffmpeg', '-loglevel', 'quiet'] + args + ['-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'],
                       input=entrada, capture_output=True, timeout=timeout)
    return r.stdout

def _baixar(chave, url):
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
    """c = vod.info(video). Funciona nos dois formatos da gravação:
    logo após a live: pedaços (vfrags) · depois de processada: arquivo inteiro (vurl, o ffmpeg pede só o trecho)."""
    if c.get('vfrags'):
        dur = c.get('vdur_frag') or 5.0
        k = max(0, min(len(c['vfrags']) - 1, int(t // dur)))
        return png_de_mp4(_baixar((c['video'], 'v', k), c['vfrags'][k]), t - k * dur)
    if c.get('vurl'):
        return _ffmpeg_png(['-ss', f'{max(0, t):.2f}', '-i', c['vurl']])
    raise SemVideo('a gravação ainda não tem vídeo disponível')

def ler_vod(video, t, info=None, titulos=None):
    """t = segundos do vídeo. Devolve {'lote','lance','fase','titulo'} ou {'erro'}; nunca levanta exceção."""
    import vod
    info = info or vod.info
    try:
        c = info(video)
        png = png_vod(c, t)
        if not png:
            # nada saiu: link expirado ou o YouTube trocou o formato da gravação -> renova e tenta 1 vez
            c = info(video, renovar=True)
            png = png_vod(c, t)
        if not png: return {'erro': 'não consegui ler a imagem do vídeo agora'}
        return conferir(ler_png(png), titulos)
    except SemVideo as e:
        return {'erro': str(e)}
    except Exception as e:
        return {'erro': f'falha lendo o vídeo: {str(e)[:120]}'}
