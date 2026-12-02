"""Caso de uso: PREÇO DE MERCADO (OLX) de um lote — só quando a pessoa clica.
A OLX bloqueia o painel (anti-robô), então quem lê é a ponte no Chrome (ponte/olx-ponte.user.js): a pessoa clica
"Buscar preço na OLX", a busca abre no Chrome, o script lê os anúncios que já estão na tela e manda para cá.
Guarda dois preços: anúncios comuns e anúncios que dizem ser de leilão/sinistro (quanto o mercado desconta por ser de leilão).
O preço comum também vai para as colunas olx_* da análise (as mesmas da planilha)."""
from ..dominio.mercado import resumo_olx
from ..dominio.veiculo import ano_modelo
from .analise_crud import ServicoAnalise


class PrecoMercado:
    def __init__(self, servico: ServicoAnalise, lotes, mercado):
        self.servico, self.lotes, self.mercado = servico, lotes, mercado

    def receber(self, lid, n, anuncios, busca='', leilao_tambem=True):
        lid, n = int(lid), int(n)
        l = self.lotes.lote(lid, n)
        if not l: raise ValueError(f'o lote {n} não existe neste leilão')
        a = self.servico.ler(lid, n) or {}
        carro = a.get('carro') or l['titulo'].split('/', 1)[-1]
        ano = ano_modelo(l['ano'])
        comum = resumo_olx(anuncios, carro, ano, busca)
        leilao = resumo_olx(anuncios, carro, ano, busca, so_leilao=True) if leilao_tambem else None
        if comum or not self.mercado.do_leilao(lid).get(n, {}).get('comum'):
            self.mercado.salvar(lid, n, 'comum', comum, busca)
        if leilao or 'leil' in (busca or '').lower():
            self.mercado.salvar(lid, n, 'leilao', leilao, busca)
        if comum and a:
            self.servico.gravar(lid, n, {k: comum[k] for k in ('olx_mediana', 'olx_n', 'olx_exemplo', 'olx_link')},
                                origem=a.get('origem') or 'manual', autor=a.get('autor'), aviso=a.get('aviso'))
        return dict(ok=True, lote=n, lidos=len(anuncios or []), comum=comum, leilao=leilao)

    def do_leilao(self, lid):
        return self.mercado.do_leilao(int(lid))
