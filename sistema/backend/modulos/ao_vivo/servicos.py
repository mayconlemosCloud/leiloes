from datetime import datetime
from decimal import Decimal
from typing import Any

from django.db import transaction

from modulos.leiloes import api as leiloes
from nucleo.dinheiro import conta_paga
from nucleo.erros import ErroDeNegocio
from nucleo.tempo_real import publicar_apos_commit

from . import dominio
from .consultas import canal_do_leilao, placar_json
from .models import Leitura, Placar


@transaction.atomic
def leitura_registrar(
    *,
    leilao_id: int,
    lote: int | None,
    lance: Decimal | None,
    fase: str,
    origem: str,
    quadro_em: datetime | None = None,
    video_t: float | None = None,
) -> dict[str, Any]:
    """Guarda a leitura, atualiza o placar e avisa todas as telas daquele leilão."""
    if not leiloes.leilao_existe(leilao_id):
        raise ErroDeNegocio('leilao_inexistente', 'Leilão não encontrado.', 404)

    Leitura.objects.create(
        leilao_id=leilao_id,
        lote_numero=lote,
        lance=lance,
        fase=fase,
        origem=origem,
        quadro_em=quadro_em,
        video_t=video_t,
    )
    placar, _ = Placar.objects.select_for_update().get_or_create(leilao_id=leilao_id)

    recentes = list(
        Leitura.objects.filter(leilao_id=leilao_id)
        .order_by('-lida_em', '-id')
        .values_list('lote_numero', flat=True)[: dominio.LEITURAS_PARA_TROCAR]
    )[::-1]
    numero = dominio.lote_confirmado(placar.lote_numero, recentes)

    if numero != placar.lote_numero:  # trocou de carro: o lance do anterior não vale para o novo
        resumo = leiloes.lote_por_numero(leilao_id, numero) if numero is not None else None
        placar.lote_numero = numero
        placar.lote_id = resumo.id if resumo else None
        placar.titulo = resumo.titulo if resumo else ''
        placar.lance = None
    else:
        resumo = leiloes.lote_resumo(placar.lote_id) if placar.lote_id else None

    voltou = video_t is not None and placar.video_t is not None and video_t < placar.video_t - 5
    if (
        lote is not None
        and lote == placar.lote_numero
        and (dominio.lance_aceito(placar.lance, lance) or (voltou and lance is not None))
    ):
        placar.lance = lance
    if fase:
        placar.fase = fase
    if quadro_em is not None or video_t is not None:
        placar.quadro_em, placar.video_t = quadro_em, video_t
    placar.comissao_pct = resumo.comissao_pct if resumo else None
    placar.taxa = resumo.taxa if resumo else None
    conta = (
        conta_paga(placar.lance, resumo.comissao_pct, resumo.taxa)
        if resumo and placar.lance is not None
        else None
    )
    placar.comissao = conta.comissao if conta else None
    placar.pagaria = conta.total if conta else None
    placar.versao += 1
    placar.save()

    dado = placar_json(leilao_id=leilao_id)
    publicar_apos_commit(canal_do_leilao(leilao_id), dado)
    return dado
