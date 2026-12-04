"""Links colados pelo usuário (puro)."""
import re

def ler_link(txt):
    """link da Freitas (LeilaoId=8208) e/ou do YouTube (watch?v= / youtu.be/ / live/) -> (leilao, video)."""
    txt = txt or ''
    lid = re.search(r'leil[aã]oId=(\d+)', txt, re.I) or re.search(r'/leiloes?/(\d{4,6})', txt, re.I)
    vid = re.search(r'(?:v=|youtu\.be/|/live/|/shorts/)([\w-]{11})', txt)
    if not vid and re.fullmatch(r'\s*[\w-]{11}\s*', txt): vid = re.search(r'([\w-]{11})', txt)     # só o id do vídeo
    return (int(lid.group(1)) if lid else None), (vid.group(1) if vid else None)

def data_do_titulo(titulo):
    """'Leilão ... 30/11/2026' -> '2026-11-30' (para sugerir de qual leilão é o vídeo)."""
    m = re.search(r'(\d{1,2})/(\d{1,2})(?:/(\d{4}))?', titulo or '')
    if not m or not m.group(3): return None
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}'

def sugerir_leilao(titulo_video, leiloes):
    """leilão do banco com a mesma data do título do vídeo (só se for um único)."""
    d = data_do_titulo(titulo_video)
    achados = [l for l in leiloes if d and l.get('data') == d]
    return achados[0]['id'] if len(achados) == 1 else None
