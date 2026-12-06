"""Consulta somente leitura das gravações locais do painel Freitas."""

import sqlite3
from contextlib import closing

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .painel_local import banco_anterior


@require_GET
def gravacoes(request, codigo=None):
    if request.META.get('REMOTE_ADDR') not in ('127.0.0.1', '::1'):
        return JsonResponse({'erro': 'Disponível apenas no computador local.'}, status=403)
    banco = banco_anterior()
    if not banco:
        return JsonResponse(
            [] if codigo is None else {'erro': 'Base local indisponível.'},
            safe=False,
            status=200 if codigo is None else 404,
        )
    with closing(sqlite3.connect(banco.as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        if codigo is None:
            rows = db.execute("""SELECT id,nome,video FROM leiloes WHERE length(video)=11
                AND EXISTS (SELECT 1 FROM leituras WHERE leituras.video=leiloes.video AND ok=1 AND lote>0 AND t BETWEEN 0 AND 86400)
                ORDER BY data DESC""")
            return JsonResponse([dict(row) for row in rows], safe=False)
        leilao = db.execute('SELECT nome,video FROM leiloes WHERE id=?', (codigo,)).fetchone()
        if not leilao or not leilao['video']:
            return JsonResponse({'erro': 'Gravação indisponível.'}, status=404)
        lotes = db.execute(
            """SELECT l.lote,l.titulo,a.fipe,a.opiniao,a.taxa,a.revenda,a.lance_maximo FROM lotes l
            LEFT JOIN analise_lote a ON a.leilao=l.leilao AND a.lote=l.lote
            WHERE l.leilao=? ORDER BY l.lote""",
            (codigo,),
        ).fetchall()
        eventos = []
        anterior = None
        for t, lote, lance, fase in db.execute(
            """SELECT t,lote,lance,fase FROM leituras
            WHERE video=? AND ok=1 AND lote>0 AND t BETWEEN 0 AND 86400 ORDER BY t,id""",
            (leilao['video'],),
        ):
            atual = (lote, lance, fase or '')
            if atual != anterior:
                eventos.append([t, *atual])
                anterior = atual
        return JsonResponse(dict(**dict(leilao), eventos=eventos, lotes=[dict(x) for x in lotes]))
