"""Lê o texto do quadro. No Windows usa o OCR do próprio sistema (winocr, grátis e rápido); no servidor
Linux usa o RapidOCR. Os dois recebem o mesmo recorte das regiões da tela."""

import asyncio
import io
import sys

from . import tela


def _recortes(png: bytes):
    from PIL import Image

    img = Image.open(io.BytesIO(png)).convert('RGB')
    if img.size != tela.TAMANHO:
        img = img.resize(tela.TAMANHO)
    for nome, caixa in tela.REGIOES.items():
        c = img.crop(caixa)
        yield nome, c.resize((c.width * 3, c.height * 3))


def _windows(png: bytes) -> dict[str, str]:
    import winocr

    async def rodar():
        return {n: (await winocr.recognize_pil(c, 'pt-BR')).text for n, c in _recortes(png)}

    return asyncio.run(rodar())


_rapid = None


def _linux(png: bytes) -> dict[str, str]:
    global _rapid
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR

    _rapid = _rapid or RapidOCR()
    out = {}
    for n, c in _recortes(png):
        res, _ = _rapid(np.array(c))
        out[n] = ' '.join(r[1] for r in res or [])
    return out


def ler(png: bytes) -> dict:
    """quadro -> {'lote','lance','fase','titulo'}."""
    textos = _windows(png) if sys.platform == 'win32' else _linux(png)
    return tela.interpretar(textos)
