"""Caso de uso: IMPORTAR UM LEILÃO para o banco (antes do leilão ou ao abrir um vídeo de leilão novo).
- lista de lotes do site (1 consulta; cópia salva em fontes/ para rodar sem internet)
- análise da planilha (fontes/faixas.json + fontes/estudo.json, exportados de leiloes_por_leiloeiro_v8.xlsx)
- estimativa pela FIPE oficial para os carros fora da planilha (motos/caminhões só marcados)
- histórico de lances já salvo (fontes/reprise_<id>.json)
"""
import json, os, threading, time
from ..dominio.veiculo import tipo_veiculo, modelo_confere
from ..portas import Leiloeiro, RepoLeiloes, RepoLotes, TabelaFipe
from .analise_crud import ServicoAnalise

# leilões conhecidos (nome amigável, data) e a gravação de cada um
CONHECIDOS = {8204: ('Freitas 30/11 – Bradesco', '2026-11-30'), 8208: ('Freitas 01/12 – Financeiras', '2026-12-01'),
              8209: ('Freitas 02/12 – Financeiras', '2026-12-02')}
VIDEOS = {8204: 'SbFwu4NrExw'}


class ImportarLeilao:
    def __init__(self, leiloes: RepoLeiloes, lotes: RepoLotes, servico: ServicoAnalise, leiloeiro: Leiloeiro, fipe: TabelaFipe, pasta_fontes):
        self.leiloes, self.lotes, self.servico, self.leiloeiro, self.fipe, self.pasta = leiloes, lotes, servico, leiloeiro, fipe, pasta_fontes
        self.andamento = {}       # leilão -> mensagem (importação em segundo plano)
        self._rodando = set()

    def _json(self, nome, padrao):
        p = os.path.join(self.pasta, nome)
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else padrao

    def semear(self):
        """garante os leilões conhecidos no banco (nome/data/vídeo)."""
        for k, (nome, data) in CONHECIDOS.items():
            if not self.leiloes.buscar(k): self.leiloes.salvar(k, nome, data, VIDEOS.get(k))

    def importar(self, lid, offline=False, log=print):
        t0 = time.time()
        faixas = self._json('faixas.json', {'lotes': {}})['lotes']
        estudo = self._json('estudo.json', {})
        lotes, aviso = self.leiloeiro.lista_offline(lid, offline)
        if aviso: log(f'  aviso: {aviso}')
        nome, data = CONHECIDOS.get(lid, (f'Leilão {lid}', None))
        self.leiloes.salvar(lid, nome if lid in CONHECIDOS or not (self.leiloes.buscar(lid) or {}).get('nome') else None, data, VIDEOS.get(lid))
        self.lotes.salvar_lotes(lid, lotes.values())
        cont = {'planilha': 0, 'fipe': 0, 'sem': 0, 'moto': 0, 'caminhao': 0, 'nao_confere': 0}
        for n, l in sorted(lotes.items()):
            k = f'F{lid}-{n}'
            veic = tipo_veiculo(l['titulo'])
            if k in faixas:
                dados = dict(faixas[k], **estudo.get(k, {}))
                mf = dados.get('modelo_fipe')
                conf = modelo_confere(l['titulo'], mf) if mf else None
                av = None if conf is not False else f'versão FIPE da planilha ("{mf}") não confere com o título do site'
                if conf is False: cont['nao_confere'] += 1
                self.servico.gravar_importacao(lid, n, 'planilha', veic, dados, conf, av); cont['planilha'] += 1
                continue
            if veic != 'carro':
                self.servico.gravar_importacao(lid, n, 'sem', veic, None, None, ('moto' if veic == 'moto' else 'caminhão') + ' — fora da análise de carros')
                cont[veic] += 1; continue
            try:
                dados, conf, av = self.fipe.estimar(l['titulo'], l['ano'], l['status'])
            except Exception as e:
                dados, conf, av = None, None, f'FIPE indisponível agora ({str(e)[:80]})'
            if dados: dados.update(estudo.get(k, {})); cont['fipe'] += 1
            else: cont['sem'] += 1
            if conf is False: cont['nao_confere'] += 1
            self.servico.gravar_importacao(lid, n, 'fipe' if dados else 'sem', veic, dados, conf, av)
        self.lotes.salvar_lances(lid, self._json(f'reprise_{lid}.json', {}))
        log(f'Leilão {lid}: {len(lotes)} lotes · planilha {cont["planilha"]} · estimados pela FIPE {cont["fipe"]} · sem estimativa {cont["sem"]}'
            f' · motos {cont["moto"]} · caminhões {cont["caminhao"]} · versão FIPE não confere {cont["nao_confere"]} · {time.time() - t0:.1f} s')
        return cont

    def em_segundo_plano(self, lid):
        """importa sem travar quem pediu (só se o leilão ainda não tem lotes). -> True se começou agora."""
        if self.lotes.titulos(lid) or lid in self.andamento: return False
        self.andamento[lid] = 'importando lotes e FIPE…'
        self._rodando.add(lid)
        def rodar():
            try:
                c = self.importar(lid, log=lambda m: self.andamento.__setitem__(lid, m))
                self.andamento[lid] = f'pronto: {sum(c.values())} lotes'
            except Exception as e:
                self.andamento[lid] = f'erro: {str(e)[:150]}'
            finally:
                self._rodando.discard(lid)
        threading.Thread(target=rodar, daemon=True).start()
        return True

    def importando(self, lid):
        return lid in self._rodando
