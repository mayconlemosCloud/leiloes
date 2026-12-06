"""Sodré Santoro. O site tem firewall anti-robô: qualquer consulta de fora volta 403, e NÃO contornamos.
No painel atual os lotes chegam pela "ponte do Chrome" (o telão que a pessoa já abriu manda os dados).
Aqui o link é reconhecido, mas a lista não pode ser lida pelo servidor: a tela avisa isso."""

import re
from decimal import Decimal

from modulos.leiloes.portas import FichaNoSite, LeilaoNoSite, LoteNoSite, NaoDaParaLer

RX_LINK = re.compile(r'sodresantoro\.com\.br/(?:app/telao/?\?(?:[^#]*&)?ref=|leilao/)(\d+)', re.I)


def reconhecer(link: str) -> LeilaoNoSite | None:
    m = RX_LINK.search(link or '')
    if not m:
        return None
    return LeilaoNoSite('sodre', 'Sodré Santoro', m.group(1), f'Sodré {m.group(1)}', Decimal(5), None)


def lotes(leilao: LeilaoNoSite) -> list[LoteNoSite]:
    raise NaoDaParaLer(
        'A Sodré bloqueia leitura por robô. Os lotes chegam pela ponte do Chrome quando aparecem no telão '
        '(ainda não ligada ao sistema novo).'
    )


def ficha(leilao: LeilaoNoSite, lote: LoteNoSite) -> FichaNoSite:
    return FichaNoSite()
