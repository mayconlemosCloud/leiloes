import json
import re
import shutil
import sqlite3
from contextlib import closing, suppress
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.http import HttpResponseForbidden
from django.shortcuts import render


def painel(request):
    """Minha conta > IA: qual IA faz a análise completa e os pareceres que já vieram do painel atual."""
    if (
        not settings.DEBUG
        or request.META.get('REMOTE_ADDR') not in ('127.0.0.1', '::1')
        or not request.user.is_authenticated
    ):
        return HttpResponseForbidden('Entre em Minha conta no painel local.')
    exe = shutil.which('claude')
    banco = banco_anterior()
    pareceres = []
    if banco:
        with closing(sqlite3.connect(banco.as_uri() + '?mode=ro', uri=True)) as con:
            for leilao, lote, titulo, modelo, bruto in con.execute(
                'SELECT p.leilao,p.lote,l.titulo,p.modelo,p.json FROM parecer_ia p LEFT JOIN lotes l '
                'ON l.leilao=p.leilao AND l.lote=p.lote ORDER BY p.quando DESC'
            ):
                with suppress(ValueError, TypeError):
                    bruto = json.dumps(json.loads(bruto), indent=2, ensure_ascii=False)
                pareceres.append((leilao, lote, titulo, modelo, bruto))
    return render(request, 'painel_local.html', dict(exe=exe, pareceres=pareceres))


def banco_anterior():
    return next(
        (
            p / 'painel' / 'leilao.db'
            for p in Path(settings.BASE_DIR).parents
            if (p / 'painel' / 'leilao.db').is_file()
        ),
        None,
    )


def video_youtube(link):
    if re.fullmatch(r'[A-Za-z0-9_-]{11}', link):
        return link
    try:
        url = urlsplit(link)
        host = url.hostname
    except ValueError:
        return ''
    partes = url.path.strip('/').split('/')
    if host == 'youtu.be':
        codigo = partes[0]
    elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com'):
        codigo = (
            parse_qs(url.query).get('v', [''])[0]
            if url.path == '/watch'
            else partes[1]
            if len(partes) == 2 and partes[0] in ('live', 'embed', 'shorts')
            else ''
        )
    else:
        return ''
    return codigo if re.fullmatch(r'[A-Za-z0-9_-]{11}', codigo) else ''


def replay(request):
    if not settings.DEBUG or request.META.get('REMOTE_ADDR') not in ('127.0.0.1', '::1'):
        return HttpResponseForbidden()
    banco = banco_anterior()
    link = request.GET.get('video', '').strip()
    video = video_youtube(link)
    erro = bool(link and not video)
    leiloes, lances, escolhido = [], [], None
    if banco:
        with closing(sqlite3.connect(banco.as_uri() + '?mode=ro', uri=True)) as con:
            leiloes = con.execute(
                'SELECT id,nome FROM leiloes WHERE id IN (SELECT leilao FROM lances) ORDER BY data DESC,id DESC'
            ).fetchall()
            ids = [i for i, _ in leiloes]
            escolhido = next(
                (i for i in ids if str(i) == request.GET.get('id')), None if link else next(iter(ids), None)
            )
            lances = con.execute(
                'SELECT a.lote,l.titulo,a.valor FROM lances a LEFT JOIN lotes l ON a.leilao=l.leilao AND a.lote=l.lote WHERE a.leilao=? AND a.valor IS NOT NULL ORDER BY a.ts,a.rowid',
                (escolhido,),
            ).fetchall()
    return render(
        request,
        'replay.html',
        dict(leiloes=leiloes, escolhido=escolhido, lances=lances, video=video, erro=erro),
    )
