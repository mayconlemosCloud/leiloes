import re
from decimal import Decimal
from functools import partial

from django.db import transaction
from django.utils import timezone

from modulos.configuracoes import api as configuracoes
from modulos.leiloes import api as leiloes
from nucleo.erros import ErroDeNegocio

from . import dominio
from .models import BuscaPreco, Mercado, PrecoRevenda

MARCAS = {
    'VW': 'Volkswagen',
    'CHEV': 'Chevrolet',
    'GM': 'Chevrolet',
    'MMC': 'Mitsubishi',
    'M.BENZ': 'Mercedes-Benz',
    'LR': 'Land Rover',
    'CAOACHERY': 'Caoa Chery',
    'CITROEN': 'Citroën',
}


def preco_registrar(
    *, lote_id: int, venda_rapida: Decimal, sem_pressa: Decimal, anuncios: int, fonte: str
) -> None:
    PrecoRevenda.objects.update_or_create(
        lote_id=lote_id,
        defaults={
            'venda_rapida': venda_rapida,
            'sem_pressa': sem_pressa,
            'anuncios': anuncios,
            'fonte': fonte,
        },
    )


def mercado_guardar(
    *,
    lote_id: int,
    tipo: str,
    mediana,
    anuncios: int,
    exemplo: str = '',
    link: str = '',
    busca: str = '',
    fonte: str = '',
) -> None:
    Mercado.objects.update_or_create(
        lote_id=lote_id,
        tipo=tipo,
        defaults={
            'mediana': Decimal(str(mediana)),
            'anuncios': anuncios,
            'exemplo': exemplo[:300],
            'link': link[:600],
            'busca': busca[:600],
            'fonte': fonte[:60],
        },
    )


def _carro(titulo: str, modelo_fipe: str) -> str:
    """nome para buscar anúncio: marca + versão FIPE (ou o título) — "Tucson 2.0" sozinho rende pouca busca."""
    carro = modelo_fipe or titulo.split('/', 1)[-1]
    marca = re.split(r'[/ ]', re.sub(r'^(I|IMP)/', '', titulo.upper()))[0]
    marca = MARCAS.get(marca, marca.title())
    return carro if marca.lower() in carro.lower() else f'{marca} {carro}'


@transaction.atomic
def busca_pedir(*, pessoa, lote_id: int) -> dict:
    """Só a equipe: a IA pesquisa anúncios À VENDA (OLX, Webmotors, iCarros...) deste carro. Roda na fila."""
    from .tarefas import buscar_preco

    if not getattr(pessoa, 'is_staff', False):
        raise ErroDeNegocio('so_equipe', 'Só a equipe pode buscar preço.', 403)
    if leiloes.lote_resumo(lote_id) is None:
        raise ErroDeNegocio('lote_inexistente', 'Lote não encontrado.', 404)
    b, criada = BuscaPreco.objects.select_for_update().get_or_create(lote_id=lote_id)
    parada = b.estado == 'pesquisando' and (timezone.now() - b.atualizado_em).total_seconds() > 600
    if criada or b.estado != 'pesquisando' or parada:
        b.estado, b.msg = 'pesquisando', 'A IA está pesquisando anúncios na internet (1 a 3 min)…'
        b.save()
        transaction.on_commit(partial(buscar_preco.enqueue, lote_id=lote_id))
    return {'estado': b.estado, 'msg': b.msg}


def busca_rodar(lote_id: int) -> None:
    """Roda no trabalhador. Igual ao "Pedir preço à IA" do painel: guarda só a mediana dos anúncios iguais."""
    lote = leiloes.lote_resumo(lote_id)
    b = BuscaPreco.objects.get(lote_id=lote_id)
    try:
        carro = _carro(lote.titulo, lote.modelo_fipe)
        pesquisa = configuracoes.pesquisa_precos()
        achados, obs = pesquisa.pesquisar(carro, lote.ano)
        anuncios = []
        for x in achados:
            t = str(x.get('titulo') or carro)
            if lote.ano and str(lote.ano) not in t:
                t = f'{t} {lote.ano}'  # a IA já buscou esse ano
            if x.get('de_leilao') or re.search(r'leil[ãa]o|/lote/', str(x.get('link') or ''), re.I):
                continue  # lote de leiloeiro não é anúncio de venda
            anuncios.append(
                {'titulo': t, 'preco': x.get('preco') or 0, 'km': x.get('km'), 'link': x.get('link') or ''}
            )
        r = dominio.resumo_anuncios(anuncios, carro, lote.ano)
        if r:
            mercado_guardar(
                lote_id=lote_id,
                tipo=Mercado.Tipo.COMUM,
                mediana=r['mediana'],
                anuncios=r['n'],
                exemplo=r['exemplo'],
                link=r['link'],
                fonte='pesquisa da IA',
            )
        fora = sum(
            1
            for x in achados
            if x.get('local') and not re.search(r'\bRJ\b|rio de janeiro', str(x['local']), re.I)
        )
        msg = f'A IA achou {len(achados)} anúncio(s)' + (f' ({fora} fora do RJ)' if fora else '')
        if not achados and obs:
            msg += f' — {obs}'
        elif achados and not r:
            msg += ' — nenhum igual o bastante para dar preço'
        b.estado, b.msg = 'pronto', msg[:300]
    except Exception as erro:  # noqa: BLE001 — a pessoa vê o motivo
        b.estado, b.msg = 'erro', str(erro)[:300]
    b.save()


def mercado_do_lote(lote_id: int) -> dict:
    itens = {m.tipo: m for m in Mercado.objects.filter(lote_id=lote_id)}
    b = BuscaPreco.objects.filter(lote_id=lote_id).first()

    def um(m):
        return (
            None
            if m is None
            else {
                'mediana': m.mediana,
                'anuncios': m.anuncios,
                'exemplo': m.exemplo,
                'link': m.link,
                'busca': m.busca,
                'fonte': m.fonte,
                'quando': m.atualizado_em,
            }
        )

    return {
        'comum': um(itens.get('comum')),
        'leilao': um(itens.get('leilao')),
        'busca': {'estado': b.estado, 'msg': b.msg} if b else None,
    }
