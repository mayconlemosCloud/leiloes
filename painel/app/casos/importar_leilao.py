"""Caso de uso: IMPORTAR UM LEILÃO para o banco (antes do leilão ou ao abrir um vídeo de leilão novo).
- lista de lotes do site (1 consulta; cópia salva em fontes/ para rodar sem internet)
- análise da planilha (fontes/faixas.json + fontes/estudo.json, exportados de leiloes_por_leiloeiro_v8.xlsx)
- estimativa pela FIPE oficial para os carros fora da planilha (motos/caminhões só marcados)
- histórico de lances já salvo (fontes/reprise_<id>.json)
"""
import json, os, threading, time
from ..dominio import ficha as regras_ficha
from ..dominio.veiculo import tipo_veiculo, modelo_confere
from ..portas import RepoLeiloes, RepoLotes, TabelaFipe
from .analise_crud import ServicoAnalise
from .leiloeiros import Leiloeiros

# leilões conhecidos (nome amigável, data) e a gravação de cada um
CONHECIDOS = {8204: ('Freitas 30/11 – Bradesco', '2026-11-30'), 8208: ('Freitas 01/12 – Financeiras', '2026-12-01'),
              8209: ('Freitas 02/12 – Financeiras', '2026-12-02')}
VIDEOS = {8204: 'SbFwu4NrExw'}


class ImportarLeilao:
    def __init__(self, leiloes: RepoLeiloes, lotes: RepoLotes, servico: ServicoAnalise, leiloeiros: Leiloeiros, fipe: TabelaFipe, pasta_fontes):
        self.leiloes, self.lotes, self.servico, self.leiloeiros, self.fipe, self.pasta = leiloes, lotes, servico, leiloeiros, fipe, pasta_fontes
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
        site, cod = self.leiloeiros.de(lid)
        lotes, aviso = site.lista_offline(cod, offline)
        if aviso: log(f'  aviso: {aviso}')
        nome, data = CONHECIDOS.get(lid, (f'Leilão {lid}', None))
        self.leiloes.salvar(lid, nome if lid in CONHECIDOS or not (self.leiloes.buscar(lid) or {}).get('nome') else None, data, VIDEOS.get(lid))
        self.lotes.salvar_lotes(lid, lotes.values())
        cont = {'planilha': 0, 'fipe': 0, 'sem': 0, 'moto': 0, 'caminhao': 0, 'nao_confere': 0}
        for n, l in sorted(lotes.items()):
            self._analise_inicial(lid, n, l, site, faixas, estudo, cont)
        self.lotes.salvar_lances(lid, self._json(f'reprise_{lid}.json', {}))
        log(f'Leilão {lid}: {len(lotes)} lotes · planilha {cont["planilha"]} · estimados pela FIPE {cont["fipe"]} · sem estimativa {cont["sem"]}'
            f' · motos {cont["moto"]} · caminhões {cont["caminhao"]} · versão FIPE não confere {cont["nao_confere"]} · {time.time() - t0:.1f} s')
        return cont

    def _analise_inicial(self, lid, n, l, site, faixas, estudo, cont):
        """planilha (se o carro bate) ou estimativa só pela FIPE. Grava a linha do lote."""
        taxa = site.taxa_padrao or l.get('taxa')
        k = self._chave_planilha(site.nome, lid, n, l, faixas)
        veic = tipo_veiculo(l['titulo'])
        if k:
            dados = dict(faixas[k], **estudo.get(k, {}))
            if taxa and dados.get('taxa') is None: dados['taxa'] = taxa
            mf = dados.get('modelo_fipe')
            conf = modelo_confere(l['titulo'], mf) if mf else None
            av = None if conf is not False else f'versão FIPE da planilha ("{mf}") não confere com o título do site'
            if conf is False: cont['nao_confere'] += 1
            self.servico.gravar_importacao(lid, n, 'planilha', veic, dados, conf, av); cont['planilha'] += 1
            return
        if veic != 'carro':
            self.servico.gravar_importacao(lid, n, 'sem', veic, None, None, ('moto' if veic == 'moto' else 'caminhão') + ' — fora da análise de carros')
            cont[veic] += 1; return
        try:
            dica = ' '.join(str(x) for x in (l.get('combustivel') and f"Combustível: {l['combustivel']}", (l.get('ficha') or {}).get('obs')) if x)
            dados, conf, av = self.fipe.estimar(l['titulo'], l['ano'], l['status'], taxa=taxa, dica=dica)
        except Exception as e:
            dados, conf, av = None, None, f'FIPE indisponível agora ({str(e)[:80]})'
        if dados:
            if site.nome == 'freitas': dados.update(estudo.get(f'F{lid}-{n}', {}))
            if l.get('km'): dados['km'] = l['km']
            fic = l.get('ficha')
            if fic:          # a ficha já chegou junto (Sodré pela ponte): o perfil de desconto sai dela, não do "carro limpo"
                cat, perf = regras_ficha.perfil(fic.get('obs'), l.get('status', ''), l['titulo'])
                dados.update({k: v for k, v in fic.items() if v is not None and k != 'obs'}, gravidade=cat, perfil=perf, desconto=None)
            cont['fipe'] += 1
        else: cont['sem'] += 1
        if conf is False: cont['nao_confere'] += 1
        self.servico.gravar_importacao(lid, n, 'fipe' if dados else 'sem', veic, dados, conf, av)

    def atualizar_fipe(self, lid, log=print):
        """tabela FIPE de um mês novo: refaz o valor FIPE (e os lances que saem dele) de cada lote do leilão, mesma versão.
        -> {'mudou','igual','sem'}."""
        lid, cont = int(lid), dict(mudou=0, igual=0, sem=0)
        for a in self.servico.ler(lid):
            if not a.get('fipe') or not a.get('modelo_fipe') or not hasattr(self.fipe, 'detalhe'): continue
            l = self.lotes.lote(lid, a['lote'])
            d = l and self.fipe.detalhe(l['titulo'], l['ano'], a['modelo_fipe'], veiculo=tipo_veiculo(l['titulo']))
            if not d: cont['sem'] += 1; continue
            if abs(d['valor'] - a['fipe']) < 1: cont['igual'] += 1; continue
            self.servico.gravar(lid, a['lote'], {'fipe': d['valor']}, origem=a.get('origem') or 'fipe', autor=a.get('autor'), aviso=a.get('aviso'))
            cont['mudou'] += 1
            log(f"  lote {a['lote']}: {a['modelo_fipe']} R$ {a['fipe']:,.0f} -> R$ {d['valor']:,.0f} ({d['mes']})")
        return cont

    def importar_lote(self, lid, l):
        """um lote que acabou de aparecer (Sodré: os lotes chegam pela ponte do Chrome, um por vez).
        Só grava a análise inicial se o lote ainda não tem nenhuma — nunca apaga a análise feita."""
        self.lotes.salvar_lotes(lid, [l])
        if self.servico.ler(lid, l['lote']): return False
        site, _ = self.leiloeiros.de(lid)
        self._analise_inicial(lid, l['lote'], l, site, self._json('faixas.json', {'lotes': {}})['lotes'], self._json('estudo.json', {}),
                              {'planilha': 0, 'fipe': 0, 'sem': 0, 'moto': 0, 'caminhao': 0, 'nao_confere': 0})
        return True

    @staticmethod
    def _chave_planilha(leiloeiro, lid, n, l, faixas):
        """linha da planilha deste lote. Freitas: 'F<leilão>-<lote>'. VIP: 'V<lote>' (a planilha não diz o evento),
        então só vale se o carro da planilha for o mesmo do título do site — nunca mistura lote de outro evento."""
        if leiloeiro == 'freitas':
            k = f'F{lid}-{n}'
            return k if k in faixas else None
        k = {'vip': f'V{n}', 'sodre': f'S{n:04d}'}.get(leiloeiro, '?')
        f = faixas.get(k)
        if not f: return None
        return k if modelo_confere(l['titulo'], f.get('modelo_fipe') or f.get('nome') or '') else None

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
