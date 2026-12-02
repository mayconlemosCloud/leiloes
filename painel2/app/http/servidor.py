"""Servidor HTTP (biblioteca padrão). Só traduz HTTP <-> rotas; páginas estáticas saem de web/."""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from .. import config
from . import rotas

PAGINAS = {'/': '/index.html', '/analises': '/analises.html'}


def criar_handler(app):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=config.WEB, **k)
        def log_message(self, *a): pass

        def _cors(self):
            origem = self.headers.get('Origin')
            if origem and origem in rotas.CORS.get(urlparse(self.path).path, ()):
                self.send_header('Access-Control-Allow-Origin', origem)
                self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
                self.send_header('Access-Control-Allow-Headers', 'Content-Type')
                self.send_header('Access-Control-Allow-Private-Network', 'true')     # página https -> localhost (Chrome)

        def end_headers(self):
            self._cors()
            # páginas e scripts nunca ficam guardados no navegador: sempre vem a versão nova do painel
            if not self.path.startswith('/hls/'): self.send_header('Cache-Control', 'no-store')
            super().end_headers()

        def _enviar(self, r):
            if isinstance(r, rotas.Resposta):
                if r.status != 200: self.send_error(r.status); return
                self.send_response(200); self.send_header('Content-Type', r.tipo)
                for k, v in r.extra.items(): self.send_header(k, v)
                self.end_headers(); self.wfile.write(r.corpo); return
            b = json.dumps(r, ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers(); self.wfile.write(b)

        def _chamar(self, fn, *extra):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            n = int(self.headers.get('Content-Length') or 0)
            corpo = self.rfile.read(n) if n else b''
            try:
                return self._enviar(fn(app, q, corpo, *extra))
            except rotas.ERROS_DE_ENTRADA as e:
                return self._enviar({'erro': str(e)})
            except Exception as e:
                try: self.send_error(500, str(e)[:100])
                except Exception: pass

        def do_GET(self):
            caminho = urlparse(self.path).path
            if caminho in rotas.GET: return self._chamar(rotas.GET[caminho])
            if caminho.startswith('/hls/'): return self._chamar(rotas.hls, caminho)
            if caminho in PAGINAS: self.path = PAGINAS[caminho]
            return super().do_GET()

        def _escrita(self, metodo):
            fn = rotas.ESCRITA.get((metodo, urlparse(self.path).path))
            if not fn: return self.send_error(404)
            return self._chamar(fn)

        def do_OPTIONS(self):
            if urlparse(self.path).path not in rotas.CORS: return self.send_error(404)
            self.send_response(204); self.end_headers()

        def do_POST(self): self._escrita('POST')
        def do_PUT(self): self._escrita('PUT')
        def do_PATCH(self): self._escrita('PATCH')
        def do_DELETE(self): self._escrita('DELETE')
    return H


def servir(app, porta):
    ThreadingHTTPServer(('127.0.0.1', porta), criar_handler(app)).serve_forever()
