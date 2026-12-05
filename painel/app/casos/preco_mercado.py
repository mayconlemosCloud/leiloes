"""Caso de uso: PREÇO DE MERCADO (OLX) de um lote — só quando a pessoa clica.
A OLX bloqueia o painel (anti-robô), então quem lê é a ponte no Chrome (ponte/olx-ponte.user.js): a pessoa clica
"Buscar preço na OLX", a busca abre no Chrome, o script lê os anúncios que já estão na tela e manda para cá.
Guarda dois preços: anúncios comuns e anúncios que dizem ser de leilão/sinistro (quanto o mercado desconta por ser de leilão).
O preço comum também vai para as colunas olx_* da análise (as mesmas da planilha)."""
import re, threading, time
from ..dominio.mercado import resumo_olx
from ..dominio.veiculo import ano_modelo
from .analise_crud import ServicoAnalise


MARCAS = {'VW': 'Volkswagen', 'CHEV': 'Chevrolet', 'GM': 'Chevrolet', 'MMC': 'Mitsubishi', 'M.BENZ': 'Mercedes-Benz', 'LR': 'Land Rover',
          'CAOACHERY': 'Caoa Chery', 'CITROEN': 'Citroën'}


class PrecoMercado:
    def __init__(self, servico: ServicoAnalise, lotes, mercado, ia=None):
        self.chegadas = {}          # (leilão, lote, 'comum'|'leilao') -> quando a busca da OLX chegou
        self.servico, self.lotes, self.mercado, self.ia = servico, lotes, mercado, ia
        self.pedidos = {}          # (leilão, lote) -> {'estado': 'pesquisando'|'pronto'|'erro', 'msg', 'quando'}

    # ---------- botão "Pedir preço à IA": a IA pesquisa anúncios na internet (só quando a pessoa clica) ----------
    def pedir_ia(self, lid, n):
        lid, n = int(lid), int(n)
        if not self.ia or not hasattr(self.ia, 'pesquisar_precos'): raise ValueError('não há IA configurada para pesquisar preços')
        l = self.lotes.lote(lid, n)
        if not l: raise ValueError(f'o lote {n} não existe neste leilão')
        st = self.pedidos.get((lid, n))
        if st and st['estado'] == 'pesquisando': return st
        st = self.pedidos[(lid, n)] = {'estado': 'pesquisando', 'msg': 'a IA está pesquisando anúncios (1 a 3 min)…', 'quando': time.time()}
        a = self.servico.ler(lid, n) or {}
        carro = a.get('carro') or l['titulo'].split('/', 1)[-1]
        marca = re.split(r'[/ ]', re.sub(r'^(I|IMP)/', '', l['titulo'].upper()))[0]
        marca = MARCAS.get(marca, marca.title())
        if marca.lower() not in carro.lower(): carro = f'{marca} {carro}'          # "Tucson 2.0" sozinho rende pouca busca
        ano = ano_modelo(l['ano'])
        def rodar():
            try:
                achados = self.ia.pesquisar_precos(carro, ano)
                anuncios = []
                for x in achados:
                    t = str(x.get('titulo') or carro)
                    if str(ano) not in t: t = f'{t} {ano}'                         # a IA já buscou esse ano
                    if x.get('de_leilao') or re.search(r'leil[ãa]o|/lote/', str(x.get('link') or ''), re.I): continue   # a IA confundia lote de leiloeiro com anúncio
                    anuncios.append(dict(titulo=t, preco=x.get('preco') or 0, km=x.get('km'), link=x.get('link') or '', detalhes=x.get('local') or ''))
                r = self.receber(lid, n, [x for x in anuncios if 'leil' not in x['titulo'].lower()], 'pesquisa da IA', leilao_tambem=False)
                fora = sum(1 for x in achados if x.get('local') and not re.search(r'\bRJ\b|rio de janeiro', str(x['local']), re.I))
                obs = getattr(self.ia, 'ultima_obs', '') or ''
                msg = f'a IA achou {len(achados)} anúncio(s)' + (f' ({fora} fora do RJ)' if fora else '')
                if not achados: msg += (f' — {obs}' if obs else '')
                elif not r['comum']: msg += ' — nenhum igual o bastante para dar preço'
                st.update(estado='pronto', msg=msg[:300])
            except Exception as e:
                st.update(estado='erro', msg=str(e)[:200])
            st['quando'] = time.time()
        threading.Thread(target=rodar, daemon=True).start()
        return st

    def chegou(self, lid, n, desde):
        """as duas buscas da OLX (comum e de leilão) deste lote chegaram depois de `desde`?"""
        return all(self.chegadas.get((lid, n, t), 0) >= desde for t in ('comum', 'leilao'))

    def situacao(self, lid):
        return {k[1]: v for k, v in self.pedidos.items() if k[0] == int(lid)}

    def receber(self, lid, n, anuncios, busca='', leilao_tambem=True):
        lid, n = int(lid), int(n)
        l = self.lotes.lote(lid, n)
        if not l: raise ValueError(f'o lote {n} não existe neste leilão')
        self.chegadas[(lid, n, 'leilao' if re.search(r'[?&]doc=3\b', busca or '') else 'comum')] = time.time()
        a = self.servico.ler(lid, n) or {}
        carro = a.get('carro') or l['titulo'].split('/', 1)[-1]
        ano = ano_modelo(l['ano'])
        if re.search(r'[?&]doc=3\b', busca or ''):                       # busca com o filtro "De leilão" da OLX: só anúncios de leilão
            comum, leilao = None, resumo_olx(anuncios, carro, ano, busca, so_leilao=True, filtro_leilao=True, anos=3)
        else:
            comum = resumo_olx(anuncios, carro, ano, busca)
            leilao = resumo_olx(anuncios, carro, ano, busca, so_leilao=True) if leilao_tambem else None
        antes = self.mercado.do_leilao(lid).get(n, {})
        def melhor(tipo, novo):
            # um resultado com MENOS anúncios não apaga um recente com mais (ex.: IA achou 1, a OLX tinha 29)
            v = antes.get(tipo)
            if not v or not v.get('n'): return True
            if not novo: return False
            return novo['olx_n'] >= v['n'] or time.time() - (v.get('quando') or 0) > 7 * 86400
        if comum and melhor('comum', comum): self.mercado.salvar(lid, n, 'comum', comum, busca)
        else: comum = None
        if (leilao or 'leil' in (busca or '').lower() or 'doc=3' in (busca or '')) and melhor('leilao', leilao): self.mercado.salvar(lid, n, 'leilao', leilao, busca)
        if comum and a:
            self.servico.gravar(lid, n, {k: comum[k] for k in ('olx_mediana', 'olx_n', 'olx_exemplo', 'olx_link')},
                                origem=a.get('origem') or 'manual', autor=a.get('autor'), aviso=a.get('aviso'))
        return dict(ok=True, lote=n, lidos=len(anuncios or []), comum=comum, leilao=leilao)

    def do_leilao(self, lid):
        return self.mercado.do_leilao(int(lid))
