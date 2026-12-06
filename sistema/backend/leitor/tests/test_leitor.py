import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from leitor.envio import Envio
from leitor.fontes import Leitura


def test_envio_manda_a_chave_e_o_corpo_certo():
    recebidos = []

    class ApiFalsa(BaseHTTPRequestHandler):
        def do_POST(self):
            corpo = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            recebidos.append((self.path, self.headers['X-Leitor-Chave'], corpo))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"lote_numero": 28}')

        def log_message(self, *args):
            pass

    servidor = HTTPServer(('127.0.0.1', 0), ApiFalsa)
    threading.Thread(target=servidor.handle_request, daemon=True).start()
    envio = Envio(f'http://127.0.0.1:{servidor.server_port}', 'segredo', leilao_id=7)

    assert envio.enviar(Leitura(28, 12800, 'disputa')) == {'lote_numero': 28}
    assert recebidos == [
        (
            '/api/ao-vivo/7/leituras',
            'segredo',
            {
                'lote': 28,
                'lance': 12800,
                'fase': 'disputa',
                'origem': 'video',
                'quadro_em': None,
                'video_t': None,
            },
        )
    ]
    servidor.server_close()
