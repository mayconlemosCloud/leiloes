"""Importa para o SQLite tudo o que o painel precisa ANTES do leilão (ver app/casos/importar_leilao.py).
Uso: python importar.py 8204 [8208 8209] [--offline]
     python importar.py --fipe 8209 900003   (refaz a FIPE com a tabela do mês mais novo)
"""
import sys
from app.montagem import App

if __name__ == '__main__':
    app = App()
    app.importar.semear()
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--fipe' in sys.argv:
        for lid in args:
            print(f'leilão {lid}:', app.importar.atualizar_fipe(int(lid)))
        sys.exit()
    for lid in (args or ['8204']):
        app.importar.importar(int(lid), offline='--offline' in sys.argv)
