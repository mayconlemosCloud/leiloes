"""Peças comuns dos testes: adaptadores falsos (sem internet) e o App montado num banco temporário."""
import os, sys, time
import pytest

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if D not in sys.path: sys.path.insert(0, D)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['OFFLINE'] = '1'          # FIPE só do cache: testes não usam internet

from app.montagem import App
from app.infra.freitas import Freitas

Q = os.path.join(D, 'testes', 'quadros')
FICHA_40 = os.path.join(D, 'testes', 'ficha_8204_40.txt')
VIDEO = 'SbFwu4NrExw'


class FichaFalsa(Freitas):
    """Freitas offline: a lista vem da cópia salva em fontes/ e a ficha de um texto (ou falha, para testar que nada trava)."""
    def __init__(self, texto=None, erro=None):
        super().__init__(os.path.join(D, 'fontes')); self.texto, self.erro = texto, erro
        self.consultas = 0
    def fotos_do_lote(self, lid, n): return []
    def ficha_texto(self, lid, n):
        self.consultas += 1
        if self.erro: raise RuntimeError(self.erro)
        return self.texto or ''
    def lista(self, lid):
        self.consultas += 1
        return self.lista_offline(lid, True)
    def lista_offline(self, lid, offline=False): return super().lista_offline(lid, True)
    def lance_vivo(self, lid, n):
        self.consultas += 1
        return 41000.0, time.time()


class VideoFalso:
    """porta FonteVideo sem YouTube."""
    def __init__(self, titulo='Leilão Freitas 30/11/2026 - Bradesco', ao_vivo=False):
        self.titulo, self.vivo = titulo, ao_vivo
    def resumo(self, video):
        return dict(video=video, titulo=self.titulo, canal='Freitas Leiloeiro', duracao=6000, ao_vivo=self.vivo, miniatura='')
    def ao_vivo(self, video): return self.vivo
    def gravacao(self, video): return dict(video=video, inicio=1764500000, duracao=6000, titulo=self.titulo, live='was_live', formato='arquivo inteiro')
    def live_agora(self): return 'LIVExxxxxxx' if self.vivo else None


class LeitorFalso:
    """porta LeitorTela: devolve o que mandarem (não abre vídeo nem OCR)."""
    def __init__(self, leitura=None): self.leitura, self.pedidos = leitura or {'erro': 'sem quadro'}, []
    def ler_gravacao(self, video, t, titulos=None): self.pedidos.append(t); return dict(self.leitura)
    def ler_live(self, titulos=None): return dict(self.leitura), time.time()


def _leit(t, lote, lance=None, fase='EM PREGÃO', quando=None, erro=None):
    return dict(video=VIDEO, t=t, quando=quando or time.time(), ok=0 if erro else 1, lote=lote, lance=lance, fase=fase, titulo='', erro=erro)


@pytest.fixture
def app(tmp_path):
    return App(banco=str(tmp_path / 'teste.db'), leiloeiro=FichaFalsa(), video=VideoFalso(), leitor=LeitorFalso(), ia_ligada=False)

@pytest.fixture
def lotes8204(app):
    app.importar.importar(8204, offline=True, log=lambda *a: None)
    return app.repos.lotes.titulos(8204)
