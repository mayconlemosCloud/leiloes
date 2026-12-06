"""Sites dos leiloeiros. Um só ponto de entrada: `Sites` reconhece o link e chama o leitor certo.
Os leitores vieram do painel atual, onde já funcionam. Regras que valem para todos:
- sempre devagar (Freitas no máximo 15 consultas por minuto; VIP uma a cada 2,5 s);
- site que bloqueia robô (Sodré) não é contornado;
- nunca dar lance, nunca clicar em nada, nunca entrar com login."""

from modulos.leiloes.portas import FichaNoSite, LeilaoNoSite, LoteNoSite, NaoDaParaLer

from . import freitas, sodre, vip

LEITORES = {'freitas': freitas, 'vip': vip, 'sodre': sodre}


class Sites:
    def reconhecer(self, link: str) -> LeilaoNoSite | None:
        for modulo in LEITORES.values():
            achou = modulo.reconhecer(link)
            if achou:
                return achou
        return None

    def lotes(self, leilao: LeilaoNoSite) -> list[LoteNoSite]:
        return LEITORES[leilao.leiloeiro].lotes(leilao)

    def ficha(self, leilao: LeilaoNoSite, lote: LoteNoSite) -> FichaNoSite:
        return LEITORES[leilao.leiloeiro].ficha(leilao, lote)

    def fotos(self, leilao: LeilaoNoSite, lote: LoteNoSite) -> list[str]:
        """só as fotos (1 consulta onde o site deixa; senão a ficha inteira)."""
        m = LEITORES[leilao.leiloeiro]
        return m.fotos(leilao, lote) if hasattr(m, 'fotos') else m.ficha(leilao, lote).fotos


__all__ = ['Sites', 'NaoDaParaLer']
