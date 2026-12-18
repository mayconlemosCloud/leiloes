"""FIPE PELO TÍTULO DO LOTE: acha a versão da tabela FIPE de um carro de leilão ("CHEV/ONIX PLUS 10TAT LTZ", "2021/2022").
- toda resposta da API fica no banco (RespostaFipe): a mesma pergunta não vai duas vezes ao site
- a versão sai de versao.escolher(): a do título, ou a MAIS BARATA das possíveis com aviso de versão incerta
Mesma lógica do painel (app/infra/fipe.py: opcoes/estimar)."""
import hashlib
import json
import re
import time

from . import cliente, nomes, versao
from .models import RespostaFipe


class Fipe:
    def __init__(self, tabela=None, post=None, pausa=0.12):
        self._post = post or cliente._post
        self.pausa = pausa
        self.tabela = tabela or self._tabela_atual()
        self._marcas = None

    # ---------- API com cópia no banco ----------
    def post(self, caminho, dados):
        chave = hashlib.sha1((caminho + '|' + json.dumps(dados, sort_keys=True)).encode()).hexdigest()
        r = RespostaFipe.objects.filter(chave=chave).values_list('resposta', flat=True).first()
        if r is not None:
            return r
        r = self._post(caminho, dados)
        RespostaFipe.objects.get_or_create(chave=chave, defaults={'caminho': caminho, 'parametros': dados, 'resposta': r})
        time.sleep(self.pausa)                     # gentil com o site da FIPE
        return r

    def _tabela_atual(self):
        return max(int(t['Codigo']) for t in self._post('ConsultarTabelaDeReferencia', {}))

    def marcas(self):
        if self._marcas is None:
            r = self.post('ConsultarMarcas', {'codigoTabelaReferencia': self.tabela, 'codigoTipoVeiculo': 1})
            self._marcas = {nomes.norm(m['Label']): int(m['Value']) for m in (r if isinstance(r, list) else [])}
        return self._marcas

    def modelos(self, marca):
        r = self.post('ConsultarModelos', {'codigoTipoVeiculo': 1, 'codigoTabelaReferencia': self.tabela, 'codigoMarca': marca})
        return r.get('Modelos', []) if isinstance(r, dict) else []

    def anos(self, marca, modelo):
        r = self.post('ConsultarAnoModelo', {'codigoTipoVeiculo': 1, 'codigoTabelaReferencia': self.tabela, 'codigoMarca': marca, 'codigoModelo': modelo})
        return r if isinstance(r, list) else []

    def preco(self, marca, modelo, ano, combustivel):
        r = self.post('ConsultarValorComTodosParametros', {
            'codigoTabelaReferencia': self.tabela, 'codigoTipoVeiculo': 1, 'codigoMarca': marca, 'codigoModelo': modelo, 'anoModelo': ano,
            'codigoTipoCombustivel': combustivel, 'tipoVeiculo': 'carro', 'tipoConsulta': 'tradicional'})
        if not isinstance(r, dict) or not r.get('Valor'):
            return None
        return dict(valor=float(cliente.valor_em_reais(r['Valor'])), mes=(r.get('MesReferencia') or '').strip(), codigo=r.get('CodigoFipe'))

    # ---------- versões possíveis ----------
    def opcoes(self, titulo, ano, maximo=40):
        """versões FIPE da marca/ano parecidas com o título, as que conferem primeiro. -> [{'modelo','valor','confere','nota','mes'}]."""
        a = nomes.ano_modelo(ano)
        if a is None:
            return []

        titulo = re.sub(r'\bT CROSS\b', 'TCROSS', (titulo or '').upper())       # 'VW/T CROSS HL' -> T-Cross (não qualquer modelo com T)
        marca, resto = nomes.marca_e_resto(titulo, self.marcas())
        tk = nomes.tokens(resto)
        if not marca or not tk:
            return []
        cil = nomes.cilindradas(nomes.modelo_do_titulo(titulo))
        cands = []
        for m in self.modelos(marca):
            lt = nomes.tokens(m['Label'])
            if tk[0] not in lt and not any(t.startswith(tk[0] + '-') for t in lt) and not (len(tk[0]) >= 4 and tk[0][:4] in nomes.norm(m['Label'])):
                continue
            nota = sum(1 for t in tk if t in lt) + (2 if cil and cil & nomes.cilindradas(m['Label']) else 0) - 0.1 * max(0, len(lt) - len(tk))
            cands.append((nota, m))
        out = []
        for nota, m in sorted(cands, key=lambda x: -x[0])[:150]:                  # o Gol tem mais de 100 versões
            anos = [y['Value'] for y in self.anos(marca, int(m['Value'])) if y['Value'].startswith(f'{a}-')]
            if not anos:
                continue
            p = self.preco(marca, int(m['Value']), a, int(anos[0].split('-')[1]))
            if p:
                out.append(dict(modelo=m['Label'], valor=p['valor'], mes=p['mes'], confere=nomes.modelo_confere(titulo, m['Label']), nota=round(nota, 2)))
            if len(out) >= maximo:
                break
        return sorted(out, key=lambda o: (not o['confere'], -o['nota']))

    def estimar(self, titulo, ano, dica=''):
        """-> {'valor','modelo','mes','incerta','aviso'} ou {'erro': motivo}. Moto/caminhão: fora (só carro)."""
        if nomes.tipo_veiculo(titulo) != 'carro':
            return {'erro': ('moto' if nomes.tipo_veiculo(titulo) == 'moto' else 'caminhão') + ' — fora da conta de carros'}
        if nomes.ano_modelo(ano) is None:
            return {'erro': 'ano do lote não lido'}
        ops = self.opcoes(titulo, ano)
        e = versao.escolher(titulo, ops, dica)
        if not e:
            return {'erro': 'não achei este carro na tabela FIPE' if not ops else f'FIPE achou "{ops[0]["modelo"]}", que não confere com o título'}
        mes = next((o['mes'] for o in ops if o['modelo'] == e['modelo']), '')
        return dict(valor=e['valor'], modelo=e['modelo'], mes=mes, incerta=e['incerta'], aviso=versao.aviso(e))
