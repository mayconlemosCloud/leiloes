"""Importa para o SQLite tudo o que o painel precisa ANTES do leilão (ver app/casos/importar_leilao.py).
Uso: python importar.py 8204 [8208 8209] [--offline]
"""
import sys
from app.montagem import App

if __name__ == '__main__':
    app = App()
    app.importar.semear()
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for lid in (args or ['8204']):
        app.importar.importar(int(lid), offline='--offline' in sys.argv)
