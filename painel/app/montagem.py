"""MONTAGEM — o único lugar que escolhe os adaptadores concretos e liga os casos de uso.
Para outro leiloeiro, outra fonte de vídeo ou IA local: troque o objeto aqui (ele só precisa seguir a porta em portas.py).
Testes montam com adaptadores falsos passando-os como argumento.
"""
from . import config
from .casos.abrir_video import AbrirVideo
from .casos.acompanhar import Acompanhar
from .casos.analisar_lote import AnalisarLote
from .casos.analise_crud import ServicoAnalise
from .casos.importar_leilao import ImportarLeilao
from .casos.leiloeiros import Leiloeiros
from .casos.ler_tela import AoVivo, FilaLeitura, LerTela
from .casos.ponte import ReceberPonte
from .casos.preco_mercado import PrecoMercado
from .casos.parecer_ia import ParecerIA


class App:
    def __init__(self, banco=None, leiloeiro=None, fipe=None, video=None, leitor=None, ia=None, ia_ligada=None, vip=None, sodre=None):
        from .infra.sqlite import Repositorios
        if leiloeiro is None:
            from .infra.freitas import Freitas
            leiloeiro = Freitas(config.FONTES)
        if vip is None:
            from .infra.vip import Vip
            vip = Vip(config.FONTES)
        if sodre is None:
            from .infra.sodre import Sodre
            sodre = Sodre(config.FONTES, config.DADOS)
        if fipe is None:
            from .infra.fipe import FipeOficial
            fipe = FipeOficial()
        if video is None:
            from .infra.youtube import YouTube
            video = YouTube(getattr(leiloeiro, 'canal_video', None))
        if leitor is None:
            from .infra.quadro import LeitorTelaWindows
            leitor = LeitorTelaWindows()
        if ia is None:
            from .infra.ia_claude import ClaudeAnalista
            ia = ClaudeAnalista(config.MODELO_IA)

        self.repos = r = Repositorios(banco or config.BANCO)
        self.leiloeiro, self.fipe, self.video, self.leitor, self.ia = leiloeiro, fipe, video, leitor, ia

        def tocar_no_proxy(v):
            from .infra import hls_proxy
            hls_proxy.video_atual = v
        self.ao_vivo = AoVivo(ao_mudar=tocar_no_proxy)

        self.leiloeiros = Leiloeiros(r.leiloes, freitas=leiloeiro, vip=vip, sodre=sodre)     # outro leiloeiro = mais um adaptador aqui
        self.analise = ServicoAnalise(r.analises, r.lotes)
        self.importar = ImportarLeilao(r.leiloes, r.lotes, self.analise, self.leiloeiros, fipe, config.FONTES)
        self.analisar = AnalisarLote(self.analise, r.lotes, r.leiloes, self.leiloeiros, fipe, ia,
                                     config.IA_LIGADA if ia_ligada is None else ia_ligada)
        self.fila = FilaLeitura(leitor, r.leituras, r.lotes, self.ao_vivo)
        self.tela = LerTela(self.fila, r.leituras, r.lotes, self.ao_vivo)
        self.abrir = AbrirVideo(video, r.leiloes, self.importar, self.ao_vivo, self.fila, self.leiloeiros)
        self.acompanhar = Acompanhar(self.leiloeiros, video, r.lotes, r.leituras, self.ao_vivo)
        self.mercado = PrecoMercado(self.analise, r.lotes, r.mercado, ia)
        from .infra.fotos import Fotos
        import os
        self.fotos = Fotos(os.path.join(os.path.dirname(banco), 'fotos') if banco else config.FOTOS)
        self.parecer_ia = ParecerIA(self.analise, r.lotes, self.leiloeiros, r.pareceres_ia, r.mercado, ia, self.fotos, fipe, self.mercado)
        self.ponte = ReceberPonte(self.leiloeiros, r.leiloes, r.lotes, r.leituras, self.importar, self.acompanhar)

    def planilha(self):
        from .infra.planilha import PlanilhaExcel
        return PlanilhaExcel(self.analise, self.repos.lotes, self.repos.planilhas)

    def iniciar_fundo(self):
        """threads de fundo: leitura da tela (OCR) e acompanhamento do site/live."""
        self.fila.iniciar()
        self.acompanhar.iniciar()
