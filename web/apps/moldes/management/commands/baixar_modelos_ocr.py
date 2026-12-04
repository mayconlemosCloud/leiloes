"""Baixa os modelos do PaddleOCR (detector + leitor) do Hugging Face (repositórios oficiais PaddlePaddle)
e monta o .tar que o PaddleOCR.js espera. O nosso servidor entrega ao navegador em /static/modelos/."""
import io
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

HF = 'https://huggingface.co/PaddlePaddle/{repo}/resolve/main/{arquivo}'
MODELOS = ['PP-OCRv6_small_det', 'PP-OCRv6_small_rec']
ARQUIVOS = ['inference.onnx', 'inference.yml']


def baixar(url, tentativas=5):
    erro = None
    for _ in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'leiloes'}), timeout=120) as r:
                return r.read()
        except (urllib.error.URLError, OSError) as e:
            erro = e
    raise CommandError(f'não consegui baixar {url}: {erro}')


class Command(BaseCommand):
    help = 'Baixa os modelos PP-OCRv6 para .modelos/ (servidos em /static/modelos/)'

    def handle(self, **_):
        pasta = Path(settings.MODELOS_OCR)
        pasta.mkdir(parents=True, exist_ok=True)
        for nome in MODELOS:
            destino = pasta / f'{nome}.tar'
            if destino.exists() and destino.stat().st_size > 1_000_000:
                self.stdout.write(f'{nome}: já existe')
                continue
            tmp = destino.with_suffix('.tmp')
            with tarfile.open(tmp, 'w', format=tarfile.USTAR_FORMAT) as tar:     # .tar sem compressão
                for arquivo in ARQUIVOS:
                    dados = baixar(HF.format(repo=f'{nome}_onnx', arquivo=arquivo))
                    info = tarfile.TarInfo(arquivo)
                    info.size = len(dados)
                    tar.addfile(info, io.BytesIO(dados))
            tmp.replace(destino)
            self.stdout.write(self.style.SUCCESS(f'{nome}: {destino.stat().st_size // 1024} KB'))
