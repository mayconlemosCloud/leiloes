"""Caso de uso: LER A TELA DO VÍDEO e montar o card — O VÍDEO MANDA (live ou gravação, tanto faz para quem olha).

FilaLeitura: fila de leituras da tela (OCR). Tudo o que é lido vai para o banco (tabela `leituras`).
  prioridade 0 = ponto que a aba está vendo · 1 = um pouco à frente · 2 = varredura do vídeo (índice "ir para o lote").
  Live: a cada ~2 s lê o último pedaço do vídeo que está tocando.
LerTela: o que o card mostra naquele ponto do vídeo, por ABA do navegador (cada aba tem o seu "último lote lido").
"""
import heapq, itertools, threading, time
from ..dominio import cena
from ..portas import LeitorTela, RepoLeituras, RepoLotes


class AoVivo:
    """a live que está tocando no painel (escolhida pelo usuário no assistente)."""
    def __init__(self, ao_mudar=None):
        self.video, self.leilao, self.erro, self.ultima = None, None, None, 0.0
        self.ao_mudar = ao_mudar or (lambda video: None)      # avisa quem toca o vídeo (proxy HLS)

    def tocar(self, video, leilao):
        self.video, self.leilao, self.erro = video, leilao, None
        self.ao_mudar(video)

    def parar(self):
        self.video = None
        self.ao_mudar(None)


class FilaLeitura:
    def __init__(self, leitor: LeitorTela, leituras: RepoLeituras, lotes: RepoLotes, ao_vivo: AoVivo):
        self.leitor, self.leituras, self.lotes, self.ao_vivo = leitor, leituras, lotes, ao_vivo
        self._fila, self._cont, self._trava = [], itertools.count(), threading.Condition()
        self._em_curso = set()
        self.posicao = {}        # video -> {aba: (t, quando)} último ponto pedido por cada aba do navegador
        self._varridos = set()
        self.stats = {'lidas': 0, 'falhas': 0, 'ms_ocr': 0.0}

    @staticmethod
    def _chave(video, t): return (video, round(t * 2))

    def pedir(self, video, t, prio=0, leilao=None):
        with self._trava:
            k = self._chave(video, t)
            if k in self._em_curso: return
            self._em_curso.add(k)
            n = next(self._cont)
            heapq.heappush(self._fila, (prio, -n if prio < 2 else t, n, video, t, leilao))   # o pedido mais novo primeiro
            self._trava.notify()

    def _ler(self, video, t, leilao):
        t0 = time.time()
        r = self.leitor.ler_gravacao(video, t, titulos=self.lotes.titulos(leilao) if leilao else None)
        self.stats['ms_ocr'] = (time.time() - t0) * 1000
        self.stats['lidas' if not r.get('erro') else 'falhas'] += 1
        self.leituras.salvar(video, t, r)
        return r

    def _trabalhador(self):
        while True:
            with self._trava:
                while not self._fila: self._trava.wait()
                prio, _, _, video, t, leilao = heapq.heappop(self._fila)
            try:
                # pedido velho: nenhuma aba está mais perto desse ponto do vídeo -> descarta
                abas = [p for p in self.posicao.get(video, {}).values() if time.time() - p[1] < 30]
                if prio < 2 and abas and all(abs(p[0] - t) > 12 for p in abas): continue
                if self.leituras.perto(video, t, 0.4, 0.4): continue
                self._ler(video, t, leilao)
            except Exception:
                pass
            finally:
                with self._trava: self._em_curso.discard(self._chave(video, t))

    def varrer(self, video, duracao, leilao, passo=30):
        """lê 1 quadro a cada `passo` s do vídeo inteiro, com prioridade baixa: vira o índice 'ir para o lote'."""
        if video in self._varridos or not duracao: return
        self._varridos.add(video)
        for t in range(15, int(duracao), passo):
            if not self.leituras.perto(video, t, 1, 1): self.pedir(video, float(t), 2, leilao)

    def _vigia_live(self):
        while True:
            t0 = time.time()
            v = self.ao_vivo
            if v.video:
                try:
                    r, quando = self.leitor.ler_live(self.lotes.titulos(v.leilao) if v.leilao else None)
                    v.erro = r.get('erro')
                    self.leituras.salvar(v.video, quando or time.time(), r)
                    v.ultima = time.time()
                except Exception as e:
                    v.erro = str(e)[:150]
                    self.leituras.salvar(v.video, time.time(), {'erro': v.erro})
            time.sleep(max(0.3, 2.0 - (time.time() - t0)))

    def iniciar(self, n=2):
        for _ in range(n): threading.Thread(target=self._trabalhador, daemon=True).start()
        threading.Thread(target=self._vigia_live, daemon=True).start()


class LerTela:
    """o card no ponto do vídeo. "Último lote lido" = o último que ESTA ABA viu no card (não a leitura mais recente do banco:
    a varredura de fundo lê pontos longe do vídeo — usar isso traria de volta o bug do card pulando para outro carro)."""
    def __init__(self, fila: FilaLeitura, leituras: RepoLeituras, lotes: RepoLotes, ao_vivo: AoVivo):
        self.fila, self.leituras, self.lotes, self.ao_vivo = fila, leituras, lotes, ao_vivo
        self.mostrado = {}       # (aba, video) -> leitura mostrada (com 'quando' = hora em que foi mostrada)

    def _com_ultimo(self, chave, r, ant, site=None):
        c = cena.montar(r, self.mostrado.get(chave), ant, site=site)
        if c['estado'] == 'ok': self.mostrado[chave] = dict(r, quando=time.time(), lance=c['lance'])
        return c

    def gravacao(self, lid, video, t, aba=''):
        """t = segundos do vídeo gravado."""
        self.fila.posicao.setdefault(video, {})[aba] = (t, time.time())
        r = self.leituras.perto(video, t)
        if not r:
            self.fila.pedir(video, t, 0, lid)
            r = self.leituras.falha_perto(video, t)
        self.fila.pedir(video, t + 2.5, 1, lid)        # já deixa o próximo pedaço lido
        return self._com_ultimo((aba, video), r, self.leituras.boas_entre(video, t - 20, t))

    def site(self, lid, aba='', validade=20, motivo='lendo o site do leiloeiro…'):
        """leiloeiro que mostra a disputa no próprio site (VIP, Sodré pela ponte): a "tela" é a última leitura gravada.
        Leitura mais velha que `validade` s = dados parados (o card avisa e nunca mostra lance velho como valendo)."""
        v = f'site:{lid}'
        r = self.leituras.mais_recente(v)
        velha = r and time.time() - r['quando'] > validade
        if velha: r = None
        base = (r or {}).get('t', time.time())
        c = self._com_ultimo((aba, v), r, self.leituras.boas_entre(v, base - 60, base))
        if not r: c['motivo'] = motivo
        c['parado'] = bool(velha) or not r
        return c

    def live(self, lid, ts=None, aba=''):
        """ts = horário real que a aba está vendo (vídeo voltado); sem ts = a ponta da live."""
        v = self.ao_vivo.video
        if not v: return dict(estado='lendo', motivo='a live terminou ou não está no ar', lote=None, ultimo_lote=None, ha=None, live_acabou=True)
        r = self.leituras.perto(v, ts, 3, 0.8) if ts else self.leituras.mais_recente(v)
        if r and time.time() - r['quando'] > 12 and not ts: r = None          # leitura velha: está travado, avisa
        site = None
        if r and r.get('lote'):
            x = self.lotes.lote(lid, r['lote'])
            if x and x['valor']: site = {'valor': x['valor'], 'ts': x['lance_ts']}
        base = (r or {}).get('t', time.time())
        c = self._com_ultimo((aba, v), r, self.leituras.boas_entre(v, base - 20, base), site)
        if not r and self.ao_vivo.erro: c['motivo'] = self.ao_vivo.erro
        return c
