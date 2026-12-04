"""Monta um vídeo com os quadros reais da Freitas (3 s cada) para testar a tela ao vivo sem live."""
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.moldes.views import CASOS


class Command(BaseCommand):
    help = 'Gera .teste/quadros.mp4 a partir de painel/testes/quadros (precisa do ffmpeg)'

    def handle(self, **_):
        origem, destino = Path(settings.QUADROS_TESTE), Path(settings.VIDEO_TESTE)
        destino.parent.mkdir(parents=True, exist_ok=True)
        lista = destino.parent / 'quadros.txt'
        linhas = []
        for c in CASOS:
            linhas += [f"file '{(origem / (c['quadro'] + '.png')).as_posix()}'", 'duration 3']
        linhas.append(linhas[-2])               # o concat do ffmpeg pede o último quadro repetido
        lista.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lista),
               '-vf', 'fps=10,format=yuv420p', '-c:v', 'libx264', '-movflags', '+faststart', str(destino)]
        try:
            subprocess.run(cmd, check=True)
        except (OSError, subprocess.CalledProcessError) as e:
            raise CommandError(f'ffmpeg falhou: {e}') from e
        self.stdout.write(self.style.SUCCESS(f'{destino} ({len(CASOS) * 3} s)'))
