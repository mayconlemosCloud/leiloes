"""Caso de uso: RECEBER A PONTE DO CHROME (leiloeiro que não deixa o painel consultar o site — Sodré).
A cada ping do telão, a ponte manda o XML que a página recebeu. Aqui ele vira:
  - leitura da "tela" (vídeo 'site:<leilão>') -> o card segue a mesma regra de "o vídeo manda"
  - lote novo no banco (título/ano/ficha) com a análise inicial (planilha se o carro bate, senão estimativa FIPE)
  - lance e situação do lote atualizados; link da transmissão para o painel
Nada de análise completa sozinha: a análise por regras só roda quando a pessoa clica.
"""
import time
from ..dominio.cena import encerrado
from ..portas import RepoLeiloes, RepoLeituras, RepoLotes
from .acompanhar import Acompanhar, video_do_site
from .importar_leilao import ImportarLeilao
from .leiloeiros import Leiloeiros


class ReceberPonte:
    def __init__(self, leiloeiros: Leiloeiros, leiloes: RepoLeiloes, lotes: RepoLotes, leituras: RepoLeituras,
                 importar: ImportarLeilao, acompanhar: Acompanhar):
        self.leiloeiros, self.leiloes, self.lotes, self.leituras, self.importar, self.acompanhar = leiloeiros, leiloes, lotes, leituras, importar, acompanhar

    def _numerar(self, site, cod, lid):
        """lotes importados antes do número existir ("Indef.") ganham o número real assim que o telão manda a lista."""
        numeros = site.numeros(cod)
        if not numeros: return
        for ref, n in self.lotes.por_ref(lid).items():
            real = numeros.get(str(ref))
            if real and real != n and self.lotes.renumerar(lid, n, real): site.renumerar(cod, n, real)

    def receber(self, leiloeiro, cod, xml, video=None):
        site = self.leiloeiros.get(leiloeiro)
        if not getattr(site, 'pela_ponte', False): raise ValueError('este leiloeiro não usa a ponte')
        cod = str(cod)
        if not cod.isdigit(): raise ValueError('código do leilão inválido')
        r, lote = site.receber(cod, xml, video)
        lid = self.leiloes.id_de(leiloeiro, cod)
        if not self.leiloes.buscar(lid):
            ev = site.evento(cod)
            self.leiloes.salvar(lid, ev['nome'], ev['data'], None, leiloeiro, cod)
            for l in site.lista(cod)[0].values(): self.importar.importar_lote(lid, l)       # lotes da planilha deste leilão
        self._numerar(site, cod, lid)
        if lote: self.importar.importar_lote(lid, lote)
        if r.get('lote') and not self.lotes.lote(lid, r['lote']):
            r = dict(r, erro=f'o telão mostra o lote {r["lote"]}; a descrição dele ainda não chegou pela ponte', lote=None)
        self.leituras.salvar(video_do_site(lid), time.time(), r)
        if r.get('lote'):
            if r.get('lance'): self.lotes.lance_site(lid, r['lote'], r['lance'], time.time())
            if encerrado(r.get('fase')): self.lotes.situacao(lid, r['lote'], r['fase'])
        if video: self.acompanhar.transmissao[lid] = video
        return dict(ok=True, leilao=lid, lote=r.get('lote'), fase=r.get('fase'), lance=r.get('lance'))
