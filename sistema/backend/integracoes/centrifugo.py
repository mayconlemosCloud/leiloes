"""Tempo real pelo Centrifugo: a API publica 1 mensagem e ele entrega para todas as telas abertas.
API HTTP: POST /api/publish com o cabeçalho X-API-Key (centrifugal.dev/docs/server/server_api)."""

import json
import time
import urllib.request
from typing import Any

import jwt
from django.conf import settings

VALIDADE_TOKEN = 60 * 60 * 12


class Centrifugo:
    def __init__(self, url: str | None = None, chave: str | None = None, segredo: str | None = None) -> None:
        self.url = (url or settings.CENTRIFUGO_URL).rstrip('/') + '/api/publish'
        self.chave = chave or settings.CENTRIFUGO_API_KEY
        self.segredo = segredo or settings.CENTRIFUGO_HMAC

    def publicar(self, canal: str, dado: dict[str, Any]) -> None:
        corpo = json.dumps({'channel': canal, 'data': dado}).encode()
        pedido = urllib.request.Request(
            self.url, data=corpo, headers={'Content-Type': 'application/json', 'X-API-Key': self.chave}
        )
        with urllib.request.urlopen(pedido, timeout=3) as resposta:
            retorno = json.loads(resposta.read() or b'{}')
        if 'error' in retorno:  # o Centrifugo responde 200 mesmo com erro
            raise RuntimeError(f'Centrifugo recusou: {retorno["error"]}')

    def token(self, pessoa_id: int | None) -> str:
        """Token de conexão (JWT HS256, `sub` = pessoa). Com ele a pessoa assina o próprio canal pessoal.
        Visitante vai com `sub` vazio: o Centrifugo trata como anônimo e só deixa assinar o placar público."""
        sub = '' if pessoa_id is None else str(pessoa_id)
        return jwt.encode({'sub': sub, 'exp': int(time.time()) + VALIDADE_TOKEN}, self.segredo, 'HS256')
