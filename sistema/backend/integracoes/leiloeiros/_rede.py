"""Consulta devagar: no máximo `por_minuto` pedidos por minuto por site, pausa de 5 min após 403/429."""

import threading
import time
import urllib.request
from collections import deque

from modulos.leiloes.portas import NaoDaParaLer

UA = 'Mozilla/5.0'


class Devagar:
    def __init__(self, por_minuto: int, nome: str) -> None:
        self.por_minuto, self.nome = por_minuto, nome
        self._feitas: deque[float] = deque()
        self._trava = threading.Lock()
        self._bloqueado_ate = 0.0
        self.abridor = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        self.abridor.addheaders = [('User-Agent', UA)]

    def pegar(self, url: str, dados: bytes | None = None, xhr: bool = False, esperar: float = 180) -> str:
        limite = time.time() + esperar
        while True:
            with self._trava:
                agora = time.time()
                if agora < self._bloqueado_ate:
                    raise NaoDaParaLer(
                        f'o site da {self.nome} pediu calma; tento de novo em {int(self._bloqueado_ate - agora)} s'
                    )
                while self._feitas and agora - self._feitas[0] > 60:
                    self._feitas.popleft()
                if len(self._feitas) < self.por_minuto:
                    self._feitas.append(agora)
                    break
                livre_em = self._feitas[0] + 60.5
            if livre_em > limite:
                raise NaoDaParaLer(f'limite de consultas por minuto da {self.nome}')
            time.sleep(max(0.5, livre_em - time.time()))
        h = {'X-Requested-With': 'XMLHttpRequest'} if xhr else {}
        try:
            with self.abridor.open(urllib.request.Request(url, data=dados, headers=h), timeout=25) as r:
                return r.read().decode('utf-8', 'ignore')
        except Exception as e:
            if '403' in str(e) or '429' in str(e):
                self._bloqueado_ate = time.time() + 300
            raise NaoDaParaLer(f'site da {self.nome} não respondeu: {str(e)[:100]}') from e


def texto(h: str) -> str:
    import html
    import re

    h = re.sub(r'<(script|style).*?</\1>', ' ', h, flags=re.S | re.I)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))).strip()


def reais(s: str):
    import re
    from decimal import Decimal

    m = re.search(r'([\d.]+,\d\d)', s or '')
    return Decimal(m.group(1).replace('.', '').replace(',', '.')) if m else None
