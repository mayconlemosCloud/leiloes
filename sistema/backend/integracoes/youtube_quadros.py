"""Quadros de um vídeo do YouTube para a IA olhar (ela não assiste vídeo por link). Usa o mesmo leitor da live
(yt-dlp acha o endereço, ffmpeg tira cada quadro só do trecho pedido, sem baixar o vídeo inteiro)."""

import re
import urllib.parse
from pathlib import Path

LINK = re.compile(r'https?://(?:www\.|m\.)?(?:youtube\.com|youtu\.be)/\S+', re.I)
QUADROS = 12
PASSO_S = 5  # um quadro a cada 5 s: cobre 1 minuto a partir do ponto do link


def links_do_youtube(texto: str) -> list[str]:
    return LINK.findall(texto or '')


def segundo_do_link(link: str) -> float:
    """t=14s, t=1m20s, t=80 ou start=80 no link → segundos (0 se não tiver)."""
    q = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
    t = (q.get('t') or q.get('start') or ['0'])[0]
    if t.isdigit():
        return float(t)
    partes = re.findall(r'(\d+)([hms])', t)
    return float(sum(int(n) * {'h': 3600, 'm': 60, 's': 1}[u] for n, u in partes))


def trecho(inicio: float, duracao: float) -> tuple[float, float]:
    """(primeiro segundo, intervalo) dos quadros. Vídeo curto: o vídeo todo. Link perto do fim: volta o trecho
    para caber 1 minuto (ex.: vídeo de 14 s com t=14s → o vídeo todo, não só o último quadro)."""
    janela = QUADROS * PASSO_S
    if not duracao:
        return inicio, PASSO_S
    if duracao <= janela:
        return 0.0, round(max(duracao - 0.5, 0) / (QUADROS - 1), 2)
    return min(inicio, duracao - janela), PASSO_S


def _mmss(s: float) -> str:
    return f'{int(s) // 60}:{int(s) % 60:02d}'


def quadros(link: str, pasta: Path) -> tuple[list[str], str]:
    """tira os quadros do trecho do link. Devolve (arquivos, descrição do trecho para a IA)."""
    from leitor.video import SemVideo, Video  # o mesmo código que lê a live para o placar

    pasta.mkdir(parents=True, exist_ok=True)
    video = Video(link)
    caminhos: list[str] = []
    try:
        if video.ao_vivo:
            png, _ = video.quadro_live()
            arq = pasta / f'{video.video}_ao_vivo.png'
            arq.write_bytes(png)
            return [str(arq)], f'vídeo {video.video} ao vivo: 1 quadro de agora'
        inicio, passo = trecho(segundo_do_link(link), video.duracao)
        for i in range(QUADROS):
            t = inicio + i * passo
            arq = pasta / f'{video.video}_{t:.1f}.png'
            if not arq.exists():
                try:
                    arq.write_bytes(video.quadro_gravacao(t))
                except SemVideo:
                    continue
            caminhos.append(str(arq))
    except SemVideo as erro:
        raise RuntimeError(f'não consegui abrir o vídeo: {erro}') from None
    if not caminhos:
        raise RuntimeError('não consegui tirar quadros desse vídeo')
    ultimo = inicio + (len(caminhos) - 1) * passo
    return caminhos, (
        f'vídeo {video.video}: {len(caminhos)} quadros de {_mmss(inicio)} a {_mmss(ultimo)}, um a cada {passo:g} s'
    )
