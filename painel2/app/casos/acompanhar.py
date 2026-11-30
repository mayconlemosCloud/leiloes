"""Caso de uso: ACOMPANHAR O SITE E A LIVE enquanto alguém está olhando (modo leve).
- site do leiloeiro: lista a cada 60 s e lance do lote da tela (+ o próximo) — bem abaixo do limite do site
- live: confere a cada ~2 min se ainda está no ar; quando acaba, o painel passa a tratar o vídeo como gravação
"""
import threading, time
from ..portas import FonteVideo, Leiloeiro, RepoLeituras, RepoLotes
from .ler_tela import AoVivo


class Acompanhar:
    def __init__(self, leiloeiro: Leiloeiro, video: FonteVideo, lotes: RepoLotes, leituras: RepoLeituras, ao_vivo: AoVivo):
        self.leiloeiro, self.video, self.lotes, self.leituras, self.ao_vivo = leiloeiro, video, lotes, leituras, ao_vivo
        self.quero = {}            # leilão -> último pedido de uma aba vendo a live (o site só é consultado se alguém está olhando)
        self.site = {'erro': None, 'lista_em': {}, 'lance_em': {}}

    def olhando(self, lid):
        self.quero[lid] = time.time()

    def _lote_na_tela(self):
        v = self.ao_vivo.video
        r = self.leituras.ultima_ok(v) if v else None
        return r['lote'] if r and time.time() - r['quando'] < 60 else None

    def passo_site(self):
        for lid, quando in list(self.quero.items()):
            if time.time() - quando > 300: self.quero.pop(lid, None); continue
            try:
                if time.time() - self.site['lista_em'].get(lid, 0) > 60:
                    self.site['lista_em'][lid] = time.time()
                    lotes, aviso = self.leiloeiro.lista(lid)
                    self.lotes.salvar_lotes(lid, lotes.values()); self.site['erro'] = aviso
                n = self._lote_na_tela()
                if n and self.ao_vivo.leilao == lid:
                    alvo = [n] + ([n + 1] if time.time() - self.site['lance_em'].get((lid, n + 1), 0) > 30 else [])
                    for k in alvo:
                        v, ts = self.leiloeiro.lance_vivo(lid, k)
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
        return dict(erro=self.site['erro'], consultas_min=self.leiloeiro.consultas_ultimo_minuto())
