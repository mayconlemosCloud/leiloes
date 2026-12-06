"""De onde vêm as leituras: o vídeo do YouTube (live ou gravação)."""

import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Leitura:
    lote: int | None
    lance: float | None
    fase: str = ''
    origem: str = 'video'
    quadro_em: str | None = None  # horário real do quadro (ISO), na live
    video_t: float | None = None  # segundo da gravação


class Fonte(Protocol):
    def leituras(self) -> Iterator[Leitura]: ...


logger = logging.getLogger('leitor')


class FonteVideo:
    """Lê o vídeo de um leilão a cada `intervalo` segundos. SEMPRE o momento mais novo:
    - live: o último pedaço que o YouTube mandou;
    - gravação: o segundo em que o relógio está (começa em `desde` e anda junto com o relógio).
    Se uma leitura demora, a próxima pula direto para o momento atual. Não existe fila, então o
    placar nunca fica para trás acumulando atraso (era o que travava o painel antigo)."""

    def __init__(
        self,
        video,
        titulos: dict[int, str],
        ler,
        intervalo: float = 2.0,
        desde: float = 0.0,
        velocidade: float = 1.0,
        quando: float | None = None,
    ) -> None:
        self.video, self.titulos, self.ler = video, titulos, ler
        self.intervalo, self.desde, self.velocidade = intervalo, desde, velocidade
        # `quando` = horário (epoch) em que o vídeo da pessoa estava em `desde`. Assim o tempo que o
        # leitor leva para ligar (buscar o vídeo no YouTube) não vira atraso no placar.
        self.quando = quando

    def _leitura(self, png: bytes, **quando) -> Leitura | None:
        from . import tela

        r = tela.conferir(self.ler(png), self.titulos)
        if r['lote'] is None and r['lance'] is None and not r['fase']:
            return None  # quadro sem placar (intervalo, propaganda, câmera no pátio)
        return Leitura(r['lote'], r['lance'], r['fase'], 'video', **quando)

    def leituras(self) -> Iterator[Leitura]:
        from .video import SemVideo

        ao_vivo = self.video.ao_vivo
        duracao = 0.0 if ao_vivo else self.video.duracao
        relogio0 = self.quando or time.time()
        demora = 2.5  # quanto a última leitura levou: lê esse tanto à frente para chegar na hora
        falhas = 0
        logger.info(
            'lendo %s (%s)', self.video.video, 'ao vivo' if ao_vivo else f'gravação desde {self.desde:.0f} s'
        )
        while True:
            t0 = time.monotonic()
            try:
                if ao_vivo:
                    png, quando = self.video.quadro_live()
                    leitura = self._leitura(png, quadro_em=quando.isoformat())
                else:
                    t = self.desde + (time.time() - relogio0) * self.velocidade + demora
                    if duracao and t > duracao:
                        logger.info('fim da gravação')
                        return
                    leitura = self._leitura(self.video.quadro_gravacao(t), video_t=round(t, 1))
                falhas = 0
                if not ao_vivo:
                    demora = 0.7 * demora + 0.3 * (time.monotonic() - t0)
                if leitura:
                    yield leitura
            except (SemVideo, OSError, TimeoutError) as erro:
                falhas += 1
                logger.warning('não li o quadro (%s): %s', falhas, erro)
                if ao_vivo and falhas >= 5:
                    ao_vivo = self.video.info(renovar=True).get('live_status') == 'is_live'
                    if not ao_vivo:
                        logger.info('a live acabou')
                        return
            time.sleep(max(0.2, self.intervalo - (time.monotonic() - t0)))
