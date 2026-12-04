"""Caso de uso: ABRIR O VÍDEO DE UM LEILÃO (assistente de entrada).
  1. a pessoa cola o link do vídeo (YouTube, ao vivo ou gravado) -> mostra título/miniatura
     ou o link do leilão de um leiloeiro que mostra a disputa no próprio site (VIP) -> o painel segue o site
  2. diz de qual leilão é (lista do banco, sugestão pela data do título, ou link da Freitas para um novo)
  3. confirma -> o painel passa a seguir ESSE vídeo (live: toca e lê a ponta; gravação: lê o ponto que a aba está vendo)
"""
from ..dominio.links import ler_link, sugerir_leilao
from ..portas import FonteVideo, RepoLeiloes
from .importar_leilao import ImportarLeilao
from .leiloeiros import Leiloeiros
from .ler_tela import AoVivo, FilaLeitura


class AbrirVideo:
    def __init__(self, video: FonteVideo, leiloes: RepoLeiloes, importar: ImportarLeilao, ao_vivo: AoVivo, fila: FilaLeitura, leiloeiros: Leiloeiros):
        self.video, self.leiloes, self.importar, self.ao_vivo, self.fila, self.leiloeiros = video, leiloes, importar, ao_vivo, fila, leiloeiros

    def leiloes_do_banco(self):
        return dict(leiloes=self.leiloes.listar(), importando={str(k): v for k, v in self.importar.andamento.items()})

    def conferir(self, link):
        """passo 1: o link é de um vídeo que abre? -> resumo do vídeo + leilões do banco + sugestão.
        Link de leilão de um leiloeiro que mostra a disputa no site (VIP) -> resumo do leilão (o painel segue o site)."""
        nome, cod = self.leiloeiros.reconhecer(link)
        if nome and self.leiloeiros.get(nome).tela_no_site: return self._conferir_site(nome, cod)
        _, vid = ler_link(link)
        if not vid: return dict(erro='não achei um vídeo do YouTube nesse link')
        try: r = self.video.resumo(vid)
        except Exception as e: return dict(erro=f'esse vídeo não abriu: {str(e)[:150]}')
        ls = self.leiloes.listar()
        por_video = next((l['id'] for l in ls if l.get('video') == vid), None)      # vídeo já usado antes com um leilão
        return dict(r, leiloes=ls, sugerido=por_video or sugerir_leilao(r.get('titulo'), ls))

    def _conferir_site(self, nome, cod):
        site = self.leiloeiros.get(nome)
        try:
            ev = site.evento(cod)
            tela = site.tela(cod)
        except Exception as e:
            return dict(erro=f'o site do leiloeiro não respondeu: {str(e)[:150]}')
        lid = self.leiloes.id_de(nome, cod)
        existe = self.leiloes.buscar(lid) or {}
        return dict(tipo='leilao', leiloeiro=nome, leiloeiro_titulo=site.titulo, codigo=cod, leilao=lid, titulo=ev['nome'], data=ev['data'],
                    total=ev.get('total'), ao_vivo=bool(tela.get('evento_em_disputa')), transmissao=tela.get('transmissao'),
                    lote_agora=tela.get('lote'), ja_no_banco=bool(existe), link=site.link_ao_vivo(cod),
                    aviso=tela.get('erro') if getattr(site, 'pela_ponte', False) else None)

    def live_do_canal(self):
        """atalho: a transmissão ao vivo de agora no canal do leiloeiro."""
        try: vid = self.video.live_agora()
        except Exception as e: return dict(erro=f'não consegui procurar a live: {str(e)[:120]}')
        if not vid: return dict(erro='nenhuma live do leiloeiro no ar agora')
        return self.conferir(vid)

    def confirmar(self, video, leilao=None, link_leilao=''):
        """passo 3: liga o vídeo ao leilão. Link da Freitas = leilão novo (importa em segundo plano).
        Link de leilão da VIP (sem vídeo): o painel segue o site; o leilão é importado em segundo plano."""
        nome, cod = self.leiloeiros.reconhecer(link_leilao)
        if nome and self.leiloeiros.get(nome).tela_no_site: return self._confirmar_site(nome, cod)
        lid, _ = ler_link(link_leilao)
        lid = lid or leilao
        if not lid: return dict(erro='não achei o número do leilão (o link da Freitas tem LeilaoId=...)')
        if not video: return dict(erro='falta o vídeo')
        lid = int(lid)
        self.leiloes.salvar(lid, None, None, video)
        self.importar.em_segundo_plano(lid)
        try: vivo = self.video.ao_vivo(video)
        except Exception as e: return dict(erro=f'o vídeo não abriu: {str(e)[:120]}')
        if vivo: self.ao_vivo.tocar(video, lid)
        nome = (self.leiloes.buscar(lid) or {}).get('nome') or f'Leilão {lid}'
        return dict(leilao=lid, nome=nome, video=video, ao_vivo=vivo, importando=self.importar.importando(lid))

    def _confirmar_site(self, nome, cod):
        site = self.leiloeiros.get(nome)
        lid = self.leiloes.id_de(nome, cod)
        if not (self.leiloes.buscar(lid) or {}).get('nome'):
            try: ev = site.evento(cod)
            except Exception as e: return dict(erro=f'o site do leiloeiro não respondeu: {str(e)[:150]}')
            self.leiloes.salvar(lid, ev['nome'], ev['data'], None, nome, cod)
        else: self.leiloes.salvar(lid, leiloeiro=nome, codigo=cod)
        self.importar.em_segundo_plano(lid)
        l = self.leiloes.buscar(lid)
        return dict(leilao=lid, nome=l.get('nome'), video=None, fonte='site', leiloeiro=nome, link=site.link_ao_vivo(cod),
                    ao_vivo=True, importando=self.importar.importando(lid))

    def seguir_live(self, video, lid):
        """o painel acha que o vídeo é live: confirma (o servidor pode ter reiniciado). -> True / False (acabou) / None (não deu para saber)."""
        if video and self.ao_vivo.video == video: return True
        try: vivo = self.video.ao_vivo(video)
        except Exception: return None
        if vivo: self.ao_vivo.tocar(video, lid)
        return vivo

    def gravacao(self, video, lid):
        """dados da gravação para o painel + começa a varredura (índice 'ir para o lote')."""
        try: g = self.video.gravacao(video)
        except Exception as e: return {'video': video, 'erro': str(e)[:150]}
        if g.get('duracao'): self.fila.varrer(video, g['duracao'], lid)
        return g
