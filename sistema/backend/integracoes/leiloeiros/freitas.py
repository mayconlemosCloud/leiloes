"""Freitas Leiloeiro. O link do leilão tem `leilaoId=8220`. Lista de lotes: 1 consulta; ficha e fotos: 1 cada."""

import html
import re
from decimal import Decimal

from modulos.leiloes.portas import FichaNoSite, LeilaoNoSite, LoteNoSite

from ._rede import Devagar, reais, texto

BASE = 'https://www.freitasleiloeiro.com.br/Leiloes/'
URL_LISTA = (
    BASE + 'ListarLotes?LeilaoId={id}&Nome=&Lote=&Categoria=1&TipoLoteId=0&FaixaValor=0&Condicao='
    '&PatioId=0&AnoModeloMin=0&AnoModeloMax=0&ArCondicionado=false&DirecaoAssistida=false&Tag=&ClienteSclId=0'
    '&PageNumber=1&TopRows=1000'
)
site = Devagar(15, 'Freitas')  # o site bloqueia o IP com excesso

N = r'(?:(?! \d{3} \d\d/\d\d/\d{4} ).)'
RX = re.compile(
    r'(?<!\d)(\d{3}) (\d\d/\d\d/\d{4}) (\d\d:\d\d) ('
    + N
    + r'+?), (\d\d)/(\d\d), '
    + N
    + r'*? R\$ ([\d.,]+) (Maior lance|Lance Inicial) (\S+) ('
    + N
    + r'+?) *(?= \d{3} \d\d/\d\d/\d{4}|$)'
)
RX_FOTO = re.compile(r"""https://cdn3\.freitasleiloeiro\.com\.br/[^"'<> )]+/LT\d+_\d+\.jpe?g""", re.I)
FIM_OBS = r'/?\s*(A CONCRETIZAÇÃO DA ARREMATAÇÃO|VE[IÍ]CULO VENDIDO NO ESTADO|CORRERÃO P/C DO COMPRADOR)'


def reconhecer(link: str) -> LeilaoNoSite | None:
    m = re.search(r'freitasleiloeiro\.com\.br.*?leil[aã]oId=(\d+)', link or '', re.I)
    if not m:
        return None
    return LeilaoNoSite('freitas', 'Freitas Leiloeiro', m.group(1), f'Freitas {m.group(1)}', Decimal(5), None)


def ler_lista(h: str) -> list[LoteNoSite]:
    h = re.sub(r'<script.*?</script>', ' ', h, flags=re.S)
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))
    out = []
    for m in RX.finditer(t):
        n = int(m.group(1))
        valor = Decimal(m.group(7).replace('.', '').replace(',', '.'))
        out.append(
            LoteNoSite(
                numero=n,
                titulo=m.group(4).strip(),
                ano=2000 + int(m.group(6)),
                lance_inicial=valor,
                ja_tem_lance=m.group(8) != 'Lance Inicial',
                link=f'{BASE}LoteDetalhes?leilaoId={{id}}&loteNumero={n}',
            )
        )
    return out


def lotes(leilao: LeilaoNoSite) -> list[LoteNoSite]:
    from dataclasses import replace

    return [
        replace(lt, link=lt.link.format(id=leilao.codigo))
        for lt in ler_lista(site.pegar(URL_LISTA.format(id=leilao.codigo)))
    ]


def fotos(leilao: LeilaoNoSite, lote: LoteNoSite) -> list[str]:
    return sorted(
        set(
            RX_FOTO.findall(
                site.pegar(
                    f'{BASE}ListarFotosLote?leilaoId={leilao.codigo}&loteNumero={lote.numero}', xhr=True
                )
            )
        )
    )[:20]


def ficha(leilao: LeilaoNoSite, lote: LoteNoSite) -> FichaNoSite:
    t = texto(site.pegar(lote.link))
    i = t.upper().find('LOTE')
    t = t[max(0, i) :][:6000]
    desc = re.search(r'Descrição completa:\s*(.*?)(?:Visitação Virtual|Informações importantes)', t)
    obs = re.search(r'Model\.Observacao[^>]*-->\s*(.*)', t)
    obs_txt = re.split(FIM_OBS, obs.group(1), maxsplit=1)[0].strip(' /') if obs else ''
    vals = [
        reais(v)
        for v in re.findall(
            r'(?:Despesas operacionais|Log[ií]stica|Taxa)[^$]{0,40}?R\$\s*([\d.]+,\d\d)', t, re.I
        )
    ]
    vals = [v for v in vals if v is not None]
    fotos = sorted(
        set(
            RX_FOTO.findall(
                site.pegar(
                    f'{BASE}ListarFotosLote?leilaoId={leilao.codigo}&loteNumero={lote.numero}', xhr=True
                )
            )
        )
    )[:20]
    descricao = ' / '.join(x for x in ((desc.group(1).strip() if desc else ''), obs_txt) if x)
    return FichaNoSite(descricao=descricao, taxa=sum(vals) if vals else None, fotos=fotos)
