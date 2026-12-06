"""Uso:
  python -m leitor --leilao 1                    lê o vídeo cadastrado no leilão (live ou gravação)
  python -m leitor --leilao 1 --video LINK       outro vídeo
  python -m leitor --leilao 1 --desde 1:23:45    gravação a partir desse ponto
A chave também pode vir da variável LEITOR_CHAVE.
127.0.0.1 e não localhost: no Windows o localhost tenta IPv6 antes e perde 2 s em cada envio."""

import argparse
import json
import logging
import os
import time
import urllib.request

from .envio import Envio
from .fontes import FonteVideo


def segundos(txt: str) -> float:
    """'1:23:45', '83:10' ou '5000' -> segundos."""
    total = 0.0
    for parte in str(txt).split(':'):
        total = total * 60 + float(parte or 0)
    return total


def agenda(api: str, leilao: int, tentativas: int = 10) -> dict:
    """A API pode estar reiniciando: tenta de novo por ~30 s antes de desistir (antes morria no 1º erro
    e a tela ficava travada no último carro lido)."""
    for n in range(tentativas):
        try:
            with urllib.request.urlopen(f'{api.rstrip("/")}/api/leiloes/{leilao}/agenda', timeout=10) as r:
                return json.loads(r.read())
        except OSError as erro:  # inclui HTTPError e URLError
            if n == tentativas - 1:
                raise SystemExit(f'A API não respondeu a agenda do leilão: {erro}') from None
            logging.warning('agenda falhou (%s), tentando de novo…', erro)
            time.sleep(3)
    raise AssertionError


def main() -> None:
    p = argparse.ArgumentParser(prog='leitor', description='Lê o vídeo de um leilão e manda para a API.')
    p.add_argument('--leilao', type=int, required=True)
    p.add_argument('--api', default=os.environ.get('LEITOR_API', 'http://127.0.0.1:8000'))
    p.add_argument('--chave', default=os.environ.get('LEITOR_CHAVE', 'leitor-do-pc'))
    p.add_argument('--video', default='', help='link do YouTube; vazio = o do leilão')
    p.add_argument('--desde', default='0', help='gravação: começar neste ponto (h:mm:ss ou segundos)')
    p.add_argument('--velocidade', type=float, default=1.0, help='gravação: 2 = o dobro da velocidade')
    p.add_argument('--quando', type=float, default=None, help='epoch em que o vídeo estava em --desde')
    p.add_argument('--intervalo', type=float, default=2.0)
    args = p.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    envio = Envio(args.api, args.chave, args.leilao)
    from . import ocr
    from .video import Video

    dados = agenda(args.api, args.leilao)
    link = args.video or dados.get('link_live') or ''
    if not link:
        raise SystemExit('Leilão sem link do vídeo: cadastre o link ou use --video.')
    titulos = {lote['numero']: lote['titulo'] for lote in dados['lotes']}
    fonte = FonteVideo(
        Video(link), titulos, ocr.ler, args.intervalo, segundos(args.desde), args.velocidade, args.quando
    )
    for leitura in fonte.leituras():
        placar = envio.enviar(leitura)
        if placar:
            logging.info(
                'lote %s · lance %s · %s · pagaria %s',
                placar['lote_numero'],
                placar['lance'],
                placar['fase'],
                placar['pagaria'],
            )


if __name__ == '__main__':
    main()
