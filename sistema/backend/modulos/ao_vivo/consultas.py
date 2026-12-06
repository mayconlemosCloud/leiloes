from typing import Any

from nucleo.saida import para_json

from .esquemas import PlacarSaida
from .models import Placar


def canal_do_leilao(leilao_id: int) -> str:
    """Canal público: o lance é o mesmo que aparece na live do leiloeiro."""
    return f'ao_vivo:leilao_{leilao_id}'


def placar_atual(*, leilao_id: int) -> dict[str, Any]:
    placar = Placar.objects.filter(pk=leilao_id).first()
    base = {'leilao_id': leilao_id, 'canal': canal_do_leilao(leilao_id)}
    if placar is None:
        return base | {
            'lote_id': None,
            'lote_numero': None,
            'titulo': '',
            'lance': None,
            'comissao_pct': None,
            'comissao': None,
            'taxa': None,
            'pagaria': None,
            'fase': '',
            'quadro_em': None,
            'video_t': None,
            'versao': 0,
            'atualizado_em': None,
        }
    return base | {
        'lote_id': placar.lote_id,
        'lote_numero': placar.lote_numero,
        'titulo': placar.titulo,
        'lance': placar.lance,
        'comissao_pct': placar.comissao_pct,
        'comissao': placar.comissao,
        'taxa': placar.taxa,
        'pagaria': placar.pagaria,
        'fase': placar.fase,
        'quadro_em': placar.quadro_em,
        'video_t': placar.video_t,
        'versao': placar.versao,
        'atualizado_em': placar.atualizado_em,
    }


def placar_json(*, leilao_id: int) -> dict[str, Any]:
    return para_json(PlacarSaida.model_validate(placar_atual(leilao_id=leilao_id)))
