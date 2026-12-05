"""Tabela FIPE oficial (veiculos.fipe.org.br) — adaptador da porta TabelaFipe.
Usa dados/bt_fipe.py (com cache em dados/fipe_oficial_cache.json; com OFFLINE=1 só o cache)."""
import re
from ..dominio import analise as regra
from ..dominio import versao as regra_versao
from ..dominio.veiculo import ano_modelo, cilindradas, modelo_confere, modelo_do_titulo

TIPOS = {'carro': (1, 'carro'), 'moto': (2, 'moto'), 'caminhao': (3, 'caminhao')}


def _bt():
    import bt_fipe
    return bt_fipe

def _salvar_cache():
    try: _bt().save()
    except Exception: pass


class FipeOficial:
    def buscar(self, titulo, ano, veiculo='carro'):
        """-> {'modelo','valor'} da 1ª versão achada (pode não conferir com o título) ou None."""
        a = ano_modelo(ano)
        if a is None: return None
        if veiculo == 'carro':
            f = _bt().match(titulo, a)
            _salvar_cache()
            return {'modelo': f['modelo'], 'valor': f['now']} if f and f.get('now') else None
        f = self._tipo(titulo, a, veiculo)
        return {'modelo': f['modelo'], 'valor': f['now']} if f else None

    def estimar(self, titulo, ano, status='', taxa=None, dica=''):
        """estimativa só pela FIPE (importação). -> (dados|None, confere, aviso).
        A versão sai de escolher(): a do título, ou a MAIS BARATA das possíveis com aviso de versão incerta."""
        bt = _bt()
        a = ano_modelo(ano)
        if a is None: return None, None, 'ano do lote não lido'
        e = None
        try: e = self.escolher(titulo, ano, dica)
        except Exception: e = None
        if e:
            r = {'modelo': e['modelo'], 'now': e['valor']}
        else:
            r = bt.match(titulo, a)
            if r and r.get('modelo') and not modelo_confere(titulo, r['modelo']):
                limpo = re.sub(r'/(NOVO|NOVA|NEW) ', '/', titulo.upper())      # 'VW/NOVO FOX' -> 'VW/FOX' (a FIPE trazia 'Gol (novo)')
                if limpo != titulo.upper(): r = bt.match(limpo, a) or r
        _salvar_cache()
        if not r or not r.get('now'): return None, None, 'não achei este carro na tabela FIPE'
        if not modelo_confere(titulo, r['modelo']): return None, False, f'FIPE achou "{r["modelo"]}", que não confere com o título — sem estimativa'
        fx = regra.faixa_fipe(r['now'], status, taxa=taxa or regra.TAXA_PADRAO)
        sinistro = fx.pop('sinistro')
        fx.update(nome=r['modelo'].title(), modelo_fipe=r['modelo'],
                  defeito='estimativa: só FIPE, sem ver defeitos/documento' + (' · lote SINISTRO/SUCATA (desconto 35%)' if sinistro else ''))
        return fx, True, regra_versao.aviso(e)

    def _tipo(self, titulo, ano_mod, veiculo):
        """motos e caminhões (tabela FIPE tipo 2 e 3). -> {'modelo','now'} ou None."""
        bt = _bt()
        cod, nome = TIPOS[veiculo]
        ref = bt.REF
        marcas = bt.post('ConsultarMarcas', {'codigoTabelaReferencia': ref, 'codigoTipoVeiculo': cod})
        if not isinstance(marcas, list): return None
        t = re.sub(r'^(I|IMP)/', '', titulo.upper())
        marca_tit = re.split(r'[/ ]', t)[0].replace('M.BENZ', 'MERCEDES').replace('VW', 'VOLKSWAGEN')
        m = next((x for x in marcas if bt.norm(x['Label']).startswith(marca_tit[:5]) or marca_tit[:5] in bt.norm(x['Label'])), None)
        if not m: return None
        mods = bt.post('ConsultarModelos', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': ref, 'codigoMarca': m['Value']})
        mods = mods.get('Modelos', []) if isinstance(mods, dict) else []
        tk = [x for x in re.split(r'[^A-Z0-9]+', modelo_do_titulo(titulo)) if x]
        if not tk: return None
        def nota(lab):
            lt = re.split(r'[^A-Z0-9]+', bt.norm(lab))
            return sum(1 for x in tk if x in lt) + (2 if tk[0] in lt or (len(tk) > 1 and tk[0] + tk[1] in ''.join(lt)) else 0)
        for md in sorted(mods, key=lambda x: -nota(x['Label']))[:15]:
            if nota(md['Label']) < 2: break
            anos = bt.post('ConsultarAnoModelo', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': ref, 'codigoMarca': m['Value'], 'codigoModelo': md['Value']})
            av = [a['Value'] for a in anos if a['Value'].startswith(f'{ano_mod}-')] if isinstance(anos, list) else []
            if not av: continue
            r = bt.post('ConsultarValorComTodosParametros', {'codigoTabelaReferencia': ref, 'codigoTipoVeiculo': cod, 'codigoMarca': m['Value'],
                        'codigoModelo': md['Value'], 'anoModelo': ano_mod, 'codigoTipoCombustivel': int(av[0].split('-')[1]),
                        'tipoVeiculo': nome, 'tipoConsulta': 'tradicional'})
            if isinstance(r, dict) and r.get('Valor'):
                _salvar_cache()
                return {'modelo': md['Label'], 'now': float(r['Valor'].replace('R$', '').replace('.', '').replace(',', '.').strip())}
        return None

    def detalhe(self, titulo, ano, modelo, veiculo='carro'):
        """o resultado oficial da versão usada, para a pessoa conferir no site da FIPE.
        -> {'codigo','mes','marca','modelo','ano','combustivel','valor'} ou None."""
        bt = _bt()
        a = ano_modelo(ano)
        if a is None or not modelo: return None
        cod, nome = TIPOS.get(veiculo, TIPOS['carro'])
        if cod == 1:
            bc = bt.brand_of(titulo)[0]
        else:
            marcas = bt.post('ConsultarMarcas', {'codigoTabelaReferencia': bt.REF, 'codigoTipoVeiculo': cod})
            t = re.sub(r'^(I|IMP)/', '', titulo.upper())
            mt = re.split(r'[/ ]', t)[0].replace('M.BENZ', 'MERCEDES').replace('VW', 'VOLKSWAGEN')
            m = next((x for x in marcas if bt.norm(x['Label']).startswith(mt[:5]) or mt[:5] in bt.norm(x['Label'])), None) if isinstance(marcas, list) else None
            bc = m and int(m['Value'])
        if not bc: return None
        mods = bt.post('ConsultarModelos', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': bt.REF, 'codigoMarca': bc})
        mods = mods.get('Modelos', []) if isinstance(mods, dict) else []
        md = next((x for x in mods if bt.norm(x['Label']).strip() == bt.norm(modelo).strip()), None)
        if not md: return None
        anos = bt.post('ConsultarAnoModelo', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': bt.REF, 'codigoMarca': bc, 'codigoModelo': int(md['Value'])})
        av = [y['Value'] for y in anos if y['Value'].startswith(f'{a}-')] if isinstance(anos, list) else []
        if not av: return None
        r = bt.post('ConsultarValorComTodosParametros', {'codigoTabelaReferencia': bt.REF, 'codigoTipoVeiculo': cod, 'codigoMarca': bc,
                    'codigoModelo': int(md['Value']), 'anoModelo': a, 'codigoTipoCombustivel': int(av[0].split('-')[1]),
                    'tipoVeiculo': nome, 'tipoConsulta': 'tradicional'})
        _salvar_cache()
        if not isinstance(r, dict) or not r.get('Valor'): return None
        return dict(codigo=r.get('CodigoFipe'), mes=(r.get('MesReferencia') or '').strip(), marca=r.get('Marca'), modelo=r.get('Modelo'),
                    ano=r.get('AnoModelo'), combustivel=r.get('Combustivel'),
                    valor=float(r['Valor'].replace('R$', '').replace('.', '').replace(',', '.').strip()))

    def escolher(self, titulo, ano, dica='', veiculo='carro'):
        """a versão FIPE do lote: a do título (siglas e dicas da página) ou, se não der para saber, a MAIS BARATA das possíveis
        (marcada como incerta, com a faixa). -> {'modelo','valor','incerta','faixa','n','motivo'} ou None."""
        if veiculo != 'carro':
            f = self.buscar(titulo, ano, veiculo)
            return dict(f, incerta=False, faixa=None, n=1, motivo='') if f else None
        return regra_versao.escolher(titulo, self.opcoes(titulo, ano, maximo=40), dica)

    def nomes(self, titulo, veiculo='moto'):
        """nomes oficiais dos modelos da marca parecidos com o título (motos/caminhões), para escolher a versão."""
        bt = _bt()
        cod = TIPOS[veiculo][0]
        marcas = bt.post('ConsultarMarcas', {'codigoTabelaReferencia': bt.REF, 'codigoTipoVeiculo': cod})
        if not isinstance(marcas, list): return []
        mt = re.split(r'[/ ]', re.sub(r'^(I|IMP)/', '', titulo.upper()))[0].replace('M.BENZ', 'MERCEDES').replace('VW', 'VOLKSWAGEN')
        m = next((x for x in marcas if bt.norm(x['Label']).startswith(mt[:5]) or mt[:5] in bt.norm(x['Label'])), None)
        if not m: return []
        mods = bt.post('ConsultarModelos', {'codigoTipoVeiculo': cod, 'codigoTabelaReferencia': bt.REF, 'codigoMarca': m['Value']})
        tk = [x for x in re.split(r'[^A-Z0-9]+', modelo_do_titulo(titulo)) if x]
        labs = [x['Label'].strip() for x in (mods.get('Modelos', []) if isinstance(mods, dict) else [])]
        _salvar_cache()
        return [l for l in labs if tk and tk[0][:3] in bt.norm(l)][:60]

    def opcoes(self, titulo, ano, maximo=10, veiculo='carro'):
        """versões FIPE da marca/ano parecidas com o título, as que conferem primeiro. -> [{'modelo','valor','confere','nota'}]."""
        if veiculo != 'carro':
            f = self.buscar(titulo, ano, veiculo)
            return [dict(modelo=f['modelo'], valor=f['valor'], confere=True, nota=0)] if f else []
        bt = _bt()
        a = ano_modelo(ano)
        if a is None: return []
        titulo = re.sub(r'\bT CROSS\b', 'TCROSS', titulo.upper())        # 'VW/T CROSS HL' -> T-Cross (não qualquer modelo com T)
        bc, rest = bt.brand_of(titulo)
        if not bc: return []
        tk = bt.tokens(rest)
        if not tk: return []
        cil = cilindradas(modelo_do_titulo(titulo))
        cands = []
        for m in bt.models(bc):
            lt = bt.tokens(m['Label'])
            if tk[0] not in lt and not any(t.startswith(tk[0] + '-') for t in lt) and not (len(tk[0]) >= 4 and tk[0][:4] in bt.norm(m['Label'])): continue   # 'UX' casa 'UX-250h'
            nota = sum(1 for t in tk if t in lt) + (2 if cil and cil & cilindradas(m['Label']) else 0) - 0.1 * max(0, len(lt) - len(tk))
            cands.append((nota, m))
        out = []
        for nota, m in sorted(cands, key=lambda x: -x[0])[:150]:                                             # ex.: o Gol tem mais de 100 versões
            yv = [y['Value'] for y in bt.years(bc, int(m['Value'])) if y['Value'].startswith(f'{a}-')]
            if not yv: continue
            v = bt.price(bc, int(m['Value']), a, bt.REF, int(yv[0].split('-')[1]))
            if v: out.append(dict(modelo=m['Label'], valor=v, confere=modelo_confere(titulo, m['Label']), nota=round(nota, 2)))
            if len(out) >= maximo: break
        _salvar_cache()
        return sorted(out, key=lambda o: (not o['confere'], -o['nota']))
