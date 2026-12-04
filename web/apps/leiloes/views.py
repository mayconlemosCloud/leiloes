from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import render


def ao_vivo(request):
    """tela do leilão ao vivo: a pessoa compartilha a aba da live; o navegador lê e calcula."""
    return render(request, 'leiloes/ao_vivo.html', {'tem_video_teste': settings.DEBUG})


def video_teste(request):
    """vídeo montado com quadros reais da Freitas (manage.py gerar_video_teste). Só no PC."""
    arq = Path(getattr(settings, 'VIDEO_TESTE', ''))
    if not settings.DEBUG or not arq.is_file():
        raise Http404
    return FileResponse(open(arq, 'rb'), content_type='video/mp4')
