"""VIP Leilões. Link: vipleiloes.com.br/evento/detalhes/<código>. Lista paginada (12 por página); taxa do edital R$ 1.900."""

import html
import re
import urllib.parse
from decimal import Decimal

from modulos.leiloes.portas import FichaNoSite, LeilaoNoSite, LoteNoSite

from ._rede import Devagar, reais, texto

BASE = 'https://www.vipleiloes.com.br'
TAXA_EDITAL = Decimal(1900)
RX_CODIGO = re.compile(
    r'vipleiloes\.com\.br/(?:eventoonline/index|evento/detalhes|evento/disputa|eventoonline)/([A-Za-z0-9]+)',
    re.I,
)
MARCAS = {
    'VOLKSWAGEN': 'VW',
    'LAND ROVER': 'LR',
    'MERCEDES-BENZ': 'M.BENZ',
    'MERCEDES BENZ': 'M.BENZ',
    'CAOA CHERY': 'CAOACHERY',
    'GM': 'CHEV',
    'MITSUBISHI': 'MMC',
    'KIA MOTORS': 'KIA',
}
site = Devagar(20, 'VIP')


def reconhecer(link: str) -> LeilaoNoSite | None:
    m = RX_CODIGO.search(link or '')
    if not m:
        return None
    cod = m.group(1).lower()
    return LeilaoNoSite('vip', 'VIP Leilões', cod, f'VIP {cod.upper()}', Decimal(5), TAXA_EDITAL)


def titulo_padrao(alt: str) -> str:
    m = re.match(r'\s*(.+?)\s+-\s+(.+)', alt or '')
    if not m:
        return (alt or '').strip().upper()
    marca = m.group(1).strip().upper()
    return f'{MARCAS.get(marca, marca)}/{m.group(2).strip().upper()}'


def ler_cartoes(h: str) -> list[LoteNoSite]:
    out = []
    for c in re.split(r'<div class="card card-lel card-anuncio', h)[1:]:
        n = re.search(r'<strong>Lote:</strong>\s*(\d+)', c)
        if not n:
            continue
        uri = re.search(r'href="/evento/anuncio/([^"]+)"', c)
        alt = re.search(r'<img[^>]*class="card-img-top[^"]*"[^>]*alt="([^"]*)"', c)
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', c, re.S)
        ano = re.search(r'\d{4}/(\d{4})', texto(h3.group(1)) if h3 else '')
        valor = re.search(r'class="valor-atual">(.*?)</span>', c, re.S)
        lances = re.search(r'(\d+)\s+Lances?', texto(c))
        tem_lance = bool(lances and int(lances.group(1)) > 0)
        out.append(
            LoteNoSite(
                numero=int(n.group(1)),
                titulo=titulo_padrao(
                    html.unescape(alt.group(1)) if alt else (texto(h3.group(1)) if h3 else '')
                ),
                ano=int(ano.group(1)) if ano else None,
                lance_inicial=reais(valor.group(1)) if valor else None,
                ja_tem_lance=tem_lance,
                link=f'{BASE}/evento/anuncio/{uri.group(1)}' if uri else '',
                ref=uri.group(1) if uri else '',
            )
        )
    return out


def lotes(leilao: LeilaoNoSite) -> list[LoteNoSite]:
    cod = leilao.codigo
    h = site.pegar(f'{BASE}/evento/detalhes/{cod}')
    form = re.search(r'<form[^>]*id="formPost".*?</form>', h, re.S)
    if not form:
        from modulos.leiloes.portas import NaoDaParaLer

        raise NaoDaParaLer('a página do leilão da VIP mudou (sem a lista de lotes)')
    campos = [
        (html.unescape(n), html.unescape(v))
        for n, v in re.findall(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', form.group(0))
        if 'Caracteristicas' not in n
    ]
    total = re.search(r'(\d+)\s+resultados encontrados', h)
    total = int(total.group(1)) if total else None
    achados: dict[int, LoteNoSite] = {}
    for pagina in range(1, 61):
        r = site.pegar(
            f'{BASE}/evento/detalhes/{cod}?SortOrder=DataInicio&pageNumber={pagina}&handler=pesquisar',
            urllib.parse.urlencode(campos).encode(),
            xhr=True,
        )
        novos = {lt.numero: lt for lt in ler_cartoes(r)}
        if not novos or set(novos) <= set(achados):
            break
        achados.update(novos)
        if total and len(achados) >= total:
            break
    return sorted(achados.values(), key=lambda lt: lt.numero)


def ficha(leilao: LeilaoNoSite, lote: LoteNoSite) -> FichaNoSite:
    if not lote.link:
        return FichaNoSite(taxa=TAXA_EDITAL)
    h = site.pegar(lote.link)
    t = texto(h)[:8000]
    obs = re.search(r'Observa[çc][õo]es\s+(.*?)\s+(?:Documentos|Acessar evento|$)', t)
    fotos = list(dict.fromkeys(re.findall(r'https://[^"\'\s]+?\.(?:jpe?g|png|webp)', h, re.I)))
    fotos = [f for f in fotos if 'anuncio' in f.lower() or 'lote' in f.lower()][:20]
    return FichaNoSite(descricao=obs.group(1).strip() if obs else '', taxa=TAXA_EDITAL, fotos=fotos)
