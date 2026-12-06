import json
import logging
import time
import urllib.error
import urllib.request
from dataclasses import asdict

from .fontes import Leitura

logger = logging.getLogger('leitor')


class Envio:
    """Manda cada leitura para a API. Se a API cair, tenta de novo sem derrubar o leitor."""

    def __init__(self, api: str, chave: str, leilao_id: int, tentativas: int = 3) -> None:
        self.url = f'{api.rstrip("/")}/api/ao-vivo/{leilao_id}/leituras'
        self.chave = chave
        self.tentativas = tentativas

    def enviar(self, leitura: Leitura) -> dict | None:
        corpo = json.dumps(asdict(leitura)).encode()
        for tentativa in range(1, self.tentativas + 1):
            pedido = urllib.request.Request(
                self.url,
                data=corpo,
                headers={'Content-Type': 'application/json', 'X-Leitor-Chave': self.chave},
            )
            try:
                with urllib.request.urlopen(pedido, timeout=5) as resposta:
                    return json.loads(resposta.read())
            except (urllib.error.URLError, TimeoutError) as erro:
                logger.warning('Envio falhou (%s/%s): %s', tentativa, self.tentativas, erro)
                time.sleep(0.5 * tentativa)
        return None
