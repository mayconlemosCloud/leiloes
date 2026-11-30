"""Painel 2 dos leilões — SQLite como fonte única; O VÍDEO MANDA (lote/lance/fase vêm da tela do vídeo).
Uso: python server.py [--porta 8767]   -> http://localhost:8766
Antes do leilão (opcional): python importar.py 8204
Arquitetura: veja app/__init__.py.
"""
import sys
from app import config
from app.montagem import App
from app.http.servidor import servir

if __name__ == '__main__':
    porta = int(sys.argv[sys.argv.index('--porta') + 1]) if '--porta' in sys.argv else config.PORTA
    app = App()
    app.importar.semear()
    if not app.repos.lotes.titulos(8204): app.importar.importar(8204, offline=True)
    app.iniciar_fundo()
    print(f'Painel 2 em http://localhost:{porta}', flush=True)
    servir(app, porta)
