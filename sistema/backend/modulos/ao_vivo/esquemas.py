from datetime import datetime
from typing import Literal

from ninja import Schema

from nucleo.tipos import Reais


class LeituraEntrada(Schema):
    lote: int | None = None
    lance: Reais | None = None
    fase: str = ''
    origem: Literal['video', 'site', 'ponte', 'manual'] = 'video'
    quadro_em: datetime | None = None  # horário real do quadro lido (live)
    video_t: float | None = None  # segundo da gravação lido


class PlacarSaida(Schema):
    """O MESMO formato vai pela API e pelo tempo real: a tela trata os dois igual."""

    leilao_id: int
    canal: str
    lote_id: int | None
    lote_numero: int | None
    titulo: str
    lance: Reais | None
    comissao_pct: Reais | None  # % do leiloeiro (ex.: 5)
    comissao: Reais | None  # em reais, sobre este lance
    taxa: Reais | None  # taxa do edital para este lote
    pagaria: Reais | None  # lance + comissao + taxa (a soma sempre bate)
    fase: str
    quadro_em: datetime | None  # de quando é o quadro que gerou este placar
    video_t: float | None  # segundo da gravação (só quando o leitor segue uma gravação)
    versao: int
    atualizado_em: datetime | None
