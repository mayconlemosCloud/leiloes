"""Qual leiloeiro (site) cuida de cada leilão. Cada leilão do banco guarda `leiloeiro` ('freitas' por padrão) e `codigo`
(na Freitas o próprio nº do leilão; na VIP o código do evento, ex. 301126bssc)."""
from ..portas import Leiloeiro, RepoLeiloes


class Leiloeiros:
    def __init__(self, leiloes: RepoLeiloes, padrao='freitas', **adaptadores: Leiloeiro):
        self.leiloes, self.padrao, self.todos = leiloes, padrao, adaptadores

    def nome_de(self, lid):
        return (self.leiloes.buscar(lid) or {}).get('leiloeiro') or self.padrao

    def de(self, lid):
        """-> (adaptador, código do leilão no site)."""
        l = self.leiloes.buscar(lid) or {}
        return self.todos[l.get('leiloeiro') or self.padrao], (l.get('codigo') or lid)

    def get(self, nome):
        return self.todos[nome]

    def reconhecer(self, link):
        """link colado -> (nome do leiloeiro, código) ou (None, None)."""
        for nome, a in self.todos.items():
            cod = a.reconhece(link)
            if cod: return nome, cod
        return None, None

    def link_lote(self, lid, n, ref=None):
        a, cod = self.de(lid)
        return a.link_lote(cod, n, ref)

    def consultas_ultimo_minuto(self):
        return sum(a.consultas_ultimo_minuto() for a in self.todos.values())
