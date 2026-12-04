"""Traz um leilão do banco do painel antigo (painel/leilao.db) para o Django. Só lê o banco do painel."""
import re
import sqlite3
from datetime import datetime
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import Leilao, Leiloeiro, Lote

NOMES = {'freitas': 'Freitas Leiloeiro', 'vip': 'VIP Leilões', 'sodre': 'Sodré Santoro'}
SEM_AVISO = re.compile(r'^\s*(normal|nada declarado.*)?\s*$', re.I)


def _dec(v):
    return None if v is None else Decimal(str(v))


def _anos(txt):
    a = [int(x) for x in re.findall(r'\d{4}', txt or '')]
    return (a[0] if a else None), (a[1] if len(a) > 1 else (a[0] if a else None))


def avisos(documento, defeitos, gravidade):
    """o que a pessoa precisa ver; nada disso mexe no limite."""
    out = []
    if documento and not SEM_AVISO.match(documento):
        out.append(f'Documento: {documento}')
    if defeitos and not SEM_AVISO.match(defeitos):
        out.append(defeitos)
    if gravidade and not SEM_AVISO.match(gravidade):
        out.append(f'Gravidade: {gravidade}')
    return out


LINK_LOTE = {'freitas': 'https://www.freitasleiloeiro.com.br/Leiloes/LoteDetalhes?leilaoId={leilao}&loteNumero={lote}'}


def importar(banco, leilao_id):
    con = sqlite3.connect(f'file:{banco}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    try:
        return _importar(con, leilao_id)
    finally:
        con.close()


@transaction.atomic
def _importar(con, leilao_id):
    linha = con.execute('select * from leiloes where id = ?', (leilao_id,)).fetchone()
    if not linha:
        raise ValueError(f'leilão {leilao_id} não está no banco do painel')
    slug = linha['leiloeiro'] or 'freitas'
    leiloeiro, _ = Leiloeiro.objects.get_or_create(slug=slug, defaults={'nome': NOMES.get(slug, slug.title())})
    data = None
    if linha['data']:
        data = timezone.make_aware(datetime.fromisoformat(linha['data']))
    leilao, _ = Leilao.objects.update_or_create(
        leiloeiro=leiloeiro, codigo=linha['codigo'] or str(leilao_id),
        defaults={'nome': linha['nome'], 'data': data, 'importado_em': timezone.now()})
    analises = {r['lote']: r for r in con.execute('select * from analise_lote where leilao = ?', (leilao_id,))}
    total = 0
    for r in con.execute('select * from lotes where leilao = ? order by lote', (leilao_id,)):
        a = analises.get(r['lote'])
        fab, mod = _anos(r['ano'])
        # o 1º valor do histórico é o lance inicial; sem histórico e sem lance, o valor do lote é o inicial
        primeiro = con.execute('select valor from lances where leilao = ? and lote = ? order by ts limit 1', (leilao_id, r['lote'])).fetchone()
        inicial = primeiro['valor'] if primeiro else (r['valor'] if not r['tem_lance'] else None)
        Lote.objects.update_or_create(leilao=leilao, numero=r['lote'], defaults={
            'titulo': r['titulo'] or '',
            'ano_fabricacao': fab, 'ano_modelo': mod,
            'taxa': _dec(a['taxa']) if a and a['taxa'] is not None else Decimal(0),
            'fipe_informada': _dec(a['fipe']) if a else None,
            'fipe_informada_modelo': (a['modelo_fipe'] or '') if a else '',
            'avisos': avisos(a['documento'], a['defeitos'], a['gravidade']) if a else [],
            'lance_inicial': _dec(inicial) if inicial else None,
            'link': LINK_LOTE.get(leiloeiro.slug, '').format(leilao=leilao.codigo, lote=r['lote']),
        })
        total += 1
    return leilao, total
