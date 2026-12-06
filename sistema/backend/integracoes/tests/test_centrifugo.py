import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import jwt
import pytest

from integracoes.centrifugo import Centrifugo

SEGREDO = 'segredo-de-teste-com-32-caracteres!'


def centrifugo_falso(resposta: bytes) -> tuple[HTTPServer, list]:
    recebidos: list = []

    class Falso(BaseHTTPRequestHandler):
        def do_POST(self):
            corpo = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            recebidos.append((self.path, self.headers['X-API-Key'], corpo))
            self.send_response(200)  # o Centrifugo responde 200 até quando recusa
            self.end_headers()
            self.wfile.write(resposta)

        def log_message(self, *args):
            pass

    servidor = HTTPServer(('127.0.0.1', 0), Falso)
    threading.Thread(target=servidor.handle_request, daemon=True).start()
    return servidor, recebidos


def test_publicar_manda_canal_dado_e_chave():
    servidor, recebidos = centrifugo_falso(b'{"result": {}}')
    Centrifugo(f'http://127.0.0.1:{servidor.server_port}', 'chave', SEGREDO).publicar(
        'ao_vivo:leilao_1', {'versao': 3}
    )
    assert recebidos == [('/api/publish', 'chave', {'channel': 'ao_vivo:leilao_1', 'data': {'versao': 3}})]
    servidor.server_close()


def test_recusa_do_centrifugo_vira_erro():
    servidor, _ = centrifugo_falso(b'{"error": {"code": 102, "message": "unknown channel"}}')
    with pytest.raises(RuntimeError, match='unknown channel'):
        Centrifugo(f'http://127.0.0.1:{servidor.server_port}', 'chave', SEGREDO).publicar('x', {})
    servidor.server_close()


@pytest.mark.parametrize(('pessoa', 'sub'), [(7, '7'), (None, '')])
def test_token_da_pessoa_e_do_visitante(pessoa, sub):
    token = Centrifugo('http://x', 'chave', SEGREDO).token(pessoa)
    assert jwt.decode(token, SEGREDO, algorithms=['HS256'])['sub'] == sub
