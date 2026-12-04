"""Caso de uso: ACOMPANHAR O SITE E A LIVE enquanto alguém está olhando (modo leve).
- Freitas: lista a cada 60 s e lance do lote que está na tela do vídeo (+ o próximo) — bem abaixo do limite do site
- VIP: a disputa está no próprio site — a cada ~6 s lê a "tela" do site (lote, situação, lance) e grava como leitura
  (vídeo 'site:<leilão>'), então o card segue a mesma regra de "o vídeo manda"
- live do YouTube: confere a cada ~2 min se ainda está no ar; quando acaba, o painel passa a tratar o vídeo como gravação
"""
import threading, time
from ..dominio.cena import encerrado
from ..portas import FonteVideo, RepoLeituras, RepoLotes
from .leiloeiros import Leiloeiros
from .ler_tela import AoVivo


def video_do_site(lid):
    return f'site:{lid}'


class Acompanhar:
    def __init__(self, leiloeiros: Leiloeiros, video: FonteVideo, lotes: RepoLotes, leituras: RepoLeituras, ao_vivo: AoVivo):
        self.leiloeiros, self.video, self.lotes, self.leituras, self.ao_vivo = leiloeiros, video, lotes, leituras, ao_vivo
        self.quero = {}            # leilão -> último pedido de uma aba olhando (o site só é consultado se alguém está olhando)
        self.site = {'erro': None, 'lista_em': {}, 'lance_em': {}}
        self.transmissao = {}      # leilão -> link da transmissão que o site informou (VIP)

    def olhando(self, lid):
        self.quero[lid] = time.time()

    def _lote_na_tela(self):
        v = self.ao_vivo.video
        r = self.leituras.ultima_ok(v) if v else None
        return r['lote'] if r and time.time() - r['quando'] < 60 else None

    def ler_site(self, lid):
        """VIP: lê a tela do site agora e grava (lote/lance/fase) — também atualiza o lote no banco."""
        site, cod = self.leiloeiros.de(lid)
        try: r = site.tela(cod)
        except Exception as e: r = {'erro': f'site: {str(e)[:120]}'}
        if r.get('transmissao'): self.transmissao[lid] = r['transmissao']
        if r.get('lote') and not self.lotes.lote(lid, r['lote']):
            r = dict(r, erro=f'o site mostra o lote {r["lote"]}, que não está na lista deste leilão (importando?)', lote=None)
        self.leituras.salvar(video_do_site(lid), time.time(), r)
        if r.get('lote'):
            if r.get('lance'): self.lotes.lance_site(lid, r['lote'], r['lance'], time.time())
            if encerrado(r.get('fase')): self.lotes.situacao(lid, r['lote'], r['fase'])
        return r

    def passo_site(self):
        for lid, quando in list(self.quero.items()):
            if time.time() - quando > 300: self.quero.pop(lid, None); continue
            try:
                site, cod = self.leiloeiros.de(lid)
                if getattr(site, 'pela_ponte', False): continue          # Sodré: os dados chegam pela ponte do Chrome
                if site.tela_no_site:
                    r = self.ler_site(lid)
                    self.site['erro'] = r.get('erro') if r.get('erro') and 'nenhum lote' not in r['erro'] else None
                    continue
                if time.time() - self.site['lista_em'].get(lid, 0) > 60:
                    self.site['lista_em'][lid] = time.time()
                    lotes, aviso = site.lista(cod)
                    self.lotes.salvar_lotes(lid, lotes.values()); self.site['erro'] = aviso
                n = self._lote_na_tela()
                if n and self.ao_vivo.leilao == lid:
                    alvo = [n] + ([n + 1] if time.time() - self.site['lance_em'].get((lid, n + 1), 0) > 30 else [])
                    for k in alvo:
                        v, ts = site.lance_vivo(cod, k)
                        self.site['lance_em'][(lid, k)] = time.time()
                        if v > 0: self.lotes.lance_site(lid, k, v, ts)
                self.site['erro'] = None
            except Exception as e:
                self.site['erro'] = str(e)[:150]

    def passo_live(self):
        v = self.ao_vivo.video
        if not v: return
        try:
            if not self.video.ao_vivo(v): self.ao_vivo.parar()
        except Exception as e:
            self.ao_vivo.erro = f'conferindo a live: {str(e)[:100]}'

    def iniciar(self):
        def site():
            while True: self.passo_site(); time.sleep(6)
        def live():
            while True: time.sleep(120); self.passo_live()
        threading.Thread(target=site, daemon=True).start()
        threading.Thread(target=live, daemon=True).start()

    def saude(self):
        return dict(erro=self.site['erro'], consultas_min=self.leiloeiros.consultas_ultimo_minuto())
