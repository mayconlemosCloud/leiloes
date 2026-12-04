"""Caso de uso: ler / gravar / apagar a análise de UM lote, sempre presa ao leilão
(só grava lote que existe NAQUELE leilão — a IA nunca mistura carros de outros leilões). Os lances saem da regra."""
from ..dominio import analise as regra
from ..dominio.analise import Invalido
from ..dominio.veiculo import modelo_confere
from ..dominio.cena import encerrado
from ..portas import RepoAnalise, RepoLotes


class ServicoAnalise:
    def __init__(self, analises: RepoAnalise, lotes: RepoLotes):
        self.analises, self.lotes = analises, lotes

    def ler(self, leilao, lote=None):
        return self.analises.ler(int(leilao), None if lote is None else int(lote))

    def gravar(self, leilao, lote, dados, origem='ia', autor=None, substituir=False, aviso=None):
        """cria/atualiza. Campos não enviados ficam como estavam (a menos que substituir=True).
        origem 'manual' valida na hora; IA/importação são tolerantes (o que não der para ler vira aviso)."""
        leilao, lote = int(leilao), int(lote)
        existe = self.lotes.lote(leilao, lote)
        if not existe: raise Invalido(f'o lote {lote} não existe no leilão {leilao} (importe o leilão antes)')
        novo, avisos = regra.limpar(dados, tolerante=origem != 'manual')
        if avisos: aviso = '; '.join(filter(None, [aviso] + avisos))
        atual = {} if substituir else (self.analises.ler(leilao, lote) or {})
        linha = regra.mesclar(atual, novo, existe['ano'])
        self.analises.salvar(leilao, lote, linha, origem, aviso, autor)
        return self.analises.ler(leilao, lote)

    def gravar_importacao(self, leilao, lote, origem, veiculo, dados, fipe_confere=None, aviso=None):
        """linha vinda da planilha/estimativa (chaves antigas aceitas). Substitui a linha toda."""
        if fipe_confere is False and not aviso: aviso = 'versão FIPE não confere com o título do lote'
        return self.gravar(leilao, lote, regra.de_chaves_antigas(dados, veiculo), origem=origem, autor='importação', substituir=True, aviso=aviso)

    def apagar(self, leilao, lote):
        return self.analises.apagar(int(leilao), int(lote))

    def tabela(self, leilao):
        """todos os lotes do leilão com a análise ao lado, alertas e se já passou (página Análises)."""
        out = []
        for r in self.lotes.lotes(leilao):
            if r.get('fipe') and r.get('modelo_fipe'): r['fipe_confere'] = modelo_confere(r['titulo'], r['modelo_fipe'])
            r['encerrado'] = encerrado(r['status'])
            r['alertas'] = regra.alertas(r)
            out.append(r)
        return out

    def lotes_painel(self, leilao):
        """lista enxuta que o painel desenha: dados do site + 'faixa' (o que decide) + alertas."""
        hist = self.lotes.historico(leilao)
        out = []
        for r in self.lotes.lotes(leilao):
            f = regra.faixa(r) if r['origem'] != 'sem' else None
            if f and r.get('modelo_fipe'): f['fipe_confere'] = modelo_confere(r['titulo'], r['modelo_fipe'])
            out.append(dict(lote=r['lote'], titulo=r['titulo'], ano=r['ano_site'], status=r['status'], valor=r['valor'] or 0,
                            tem_lance=bool(r['tem_lance']), lance_ts=r['lance_ts'], faixa=f, ref=r.get('ref'), origem=r['origem'], veiculo=r['veiculo'],
                            aviso=r.get('aviso'), alertas=regra.alertas(dict(r, fipe_confere=(f or {}).get('fipe_confere'))) if f else [],
                            hist=hist.get(r['lote'], [])[-8:]))
        return out
