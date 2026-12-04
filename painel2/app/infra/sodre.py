"""Sodré Santoro (adaptador da porta Leiloeiro) — os dados chegam PELA PONTE do Chrome.
O site da Sodré tem firewall anti-robô (Azion): qualquer consulta do Python volta 403, e não tentamos contornar isso.
Então o painel nunca consulta a Sodré: um userscript (ponte/sodre-ponte.user.js) roda no telão que a pessoa já abriu no
Chrome, pega a resposta XML que a própria página recebe no "ping" e manda para o painel (POST /api/ponte/sodre).
Nada de requisições extras à Sodré, nada de lance, nada de clique.

XML do ping (iso-8859-1): <lote_list><item nu_lote lote_id/></lote_list> (todos os lotes) · <sslo_status><lote …/></sslo_status>
(nu_lote, lote_id, descricao, desc_lote, st_lote = fase (ter é só o relógio), vl_lanceinicial, lote_aovivo, lote_id_aovivo, nm_info_taxa…) ·
<lance_list><item f_lance total taxa …/></lance_list> (o 1º é o maior lance) · <refresh time/> · <usuario …/> (dado pessoal:
descartado logo na leitura, nunca gravado).
"""
import json, os, re, threading, time
import xml.etree.ElementTree as ET
from ..dominio import ficha as regras_ficha
from ..dominio.tela import normaliza_fase

# fase do lote no telão = st_lote (mesma tabela do Telao.js da Sodré). O atributo 'ter' é só o texto do relógio ("Homologando").
FASE_ST_LOTE = {'1': 'ABERTO', '2': 'DOU-LHE UMA', '3': 'DOU-LHE DUAS', '4': 'EM PREGÃO', '5': 'VENDIDO',
                '6': 'SEM LICITANTE', '7': 'CONDICIONAL', '8': 'REPASSE', '9': 'RETIRADO'}

TELAO = 'https://leilao.sodresantoro.com.br/app/telao/?ref={cod}'
RX_LINK = re.compile(r'sodresantoro\.com\.br/(?:app/telao/?\?(?:[^#]*&)?ref=|leilao/)(\d+)', re.I)
MARCAS = {'VW': 'VW', 'VOLKSWAGEN': 'VW', 'GM': 'CHEV', 'CHEVROLET': 'CHEV', 'MERCEDES-BENZ': 'M.BENZ', 'LAND ROVER': 'LR', 'MERCEDES': 'M.BENZ', 'MB': 'M.BENZ', 'LAND': 'LR',
          'MITSUBISHI': 'MMC', 'CAOA': 'CAOACHERY'}


def _num(s):
    """'88.800' / '98.342,89' / '88800.00' -> float."""
    s = str(s or '').strip()
    if not s: return None
    if ',' in s: s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', s): s = s.replace('.', '')
    try: return float(s)
    except ValueError: return None

def _campos(el):
    """atributos + texto dos filhos de um elemento -> dict (o XML da Sodré usa os dois jeitos)."""
    d = dict(el.attrib)
    for f in el:
        if len(f) == 0 and (f.text or '').strip(): d.setdefault(f.tag, f.text.strip())
    return d

def ler_xml(texto):
    """resposta do ping do telão -> {refresh, lotes: [{nu, lote_id}], status: {...}, lances: [...]}. Sem dados pessoais."""
    t = re.sub(r'^\s*<\?xml[^>]*\?>', '', texto or '')
    t = re.sub(r'<usuario\b[^>]*?(/>|>.*?</usuario>)', '', t, flags=re.S | re.I)          # e-mail do usuário: fora
    raiz = ET.fromstring(t)
    achar = lambda tag: raiz if raiz.tag == tag else raiz.find(f'.//{tag}')
    ll, st, la, rf = achar('lote_list'), achar('sslo_status'), achar('lance_list'), achar('refresh')
    lotes = [dict(nu=int(i.get('nu_lote')), lote_id=i.get('lote_id')) for i in (ll if ll is not None else []) if (i.get('nu_lote') or '').isdigit()]
    status = {}
    if st is not None:
        lote = st.find('lote')
        status = _campos(lote if lote is not None else st)
    lances = [_campos(i) for i in (la if la is not None else [])]
    det = st.find('detalhe') if st is not None else None
    return dict(refresh=_num((rf.get('time') if rf is not None else None)), lotes=lotes, status=status, lances=lances,
                detalhe=dict(det.attrib) if det is not None else {})

def titulo_padrao(descricao):
    """'NISSAN FRONTIER LE 25 X4 11/11' -> ('NISSAN/FRONTIER LE 25 X4', '2011/2011') (mesmo formato da Freitas)."""
    d = re.sub(r'\s+', ' ', descricao or '').strip().upper()
    m = re.search(r'\s(\d{2})/(\d{2})\s*$', d)
    seculo = lambda a: ('19' if int(a) > 40 else '20') + a                 # 95 -> 1995 · 22 -> 2022
    ano = f'{seculo(m.group(1))}/{seculo(m.group(2))}' if m else ''
    if m: d = d[:m.start()].strip()
    if '/' in d.split(' ')[0] or ' ' not in d: return d, ano
    marca, resto = d.split(' ', 1)
    return f'{MARCAS.get(marca, marca)}/{resto}', ano

def ler_ficha(desc_lote, nm_info_taxa='', detalhe=None):
    """ficha do lote -> {obs, defeitos, taxa, patio, km, documento, logistica_pct}.
    Taxa = valores fixos em R$ do nm_info_taxa (ex.: "Depósito de Bens: R$ 2.350,00"). A comissão de 5% fica de fora (a regra já
    conta) e a "Logística 3% do valor do lance" vira aviso (é % do lance, não valor fixo). NÃO usar o campo `taxa` do lance:
    ele já inclui a comissão."""
    det = detalhe or {}
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', desc_lote or '')).strip()
    u = t.upper()
    itens = []
    monta = det.get('monta') or (re.search(r'(PEQUENA|M[ÉE]DIA|GRANDE) MONTA', u).group(0).title() if re.search(r'(PEQUENA|M[ÉE]DIA|GRANDE) MONTA', u) else '')
    if monta: itens.append(monta)
    for rx, txt in ((r'AIR.?BAGS?\s*:?\s*DANIFICAD', 'air-bags danificados'), (r'SEM CHAVE', 'sem chave'), (r'MOTOR DANIFICAD', 'motor danificado'),
                    (r'ALAGAD|ENCHENTE', 'alagamento'), (r'BLINDAD', 'blindado'), (r'REMARCAD', 'chassi/motor remarcado'),
                    (r'N[ÃA]O FUNCIONA|SEM FUNCIONAMENTO', 'não funciona'), (r'SUCATA', 'sucata')):
        if re.search(rx, u): itens.append(txt)
    log = re.search(r'LOG[ÍI]STICA[^%]{0,40}?(\d+(?:[.,]\d+)?)\s*%', (nm_info_taxa or '') + ' ' + t, re.I)
    pct = _num(log.group(1)) / 100 if log else None
    fixos = [_num(v) for k, v in re.findall(r'(Dep[óo]sito[^:,]*|Taxa[^:,]*|Despesa[^:,]*|Despachante[^:,]*):\s*R\$\s*([\d.]+,\d\d)', nm_info_taxa or '', re.I)]
    m_km = re.search(r'\bKM\s*:?\s*([\d.]+)', u)
    km = det.get('km') or (m_km.group(1) if m_km else None)
    patio = re.search(r"-\s*([A-Za-zÀ-ú .']+/[A-Z]{2})", det.get('patio') or t)
    defeitos = ' · '.join(itens) or 'Nada separado como defeito (ver ficha)'
    if pct: defeitos += f' · logística {pct * 100:.0f}% do lance a pagar à parte'
    return dict(obs=f'{defeitos} / {t}'[:1500], defeitos=defeitos, taxa=sum(x for x in fixos if x) or None, logistica_pct=pct,
                patio=patio.group(1).strip() if patio else None, km=_num(km), documento=regras_ficha.documento(t))

def leitura(p):
    """XML já lido -> leitura no formato da tela (o card usa a mesma regra de 'o vídeo manda')."""
    s = p.get('status') or {}
    no_ar = s.get('lote_aovivo') or s.get('nu_lote')
    if not no_ar or not str(no_ar).isdigit() or int(no_ar) == 0: return {'erro': 'nenhum lote no ar no telão agora'}
    n = int(no_ar)
    mesmo = not s.get('lote_id_aovivo') or s.get('lote_id_aovivo') == s.get('lote_id')        # o status é do lote que está no ar?
    maior = p['lances'][0] if p.get('lances') else None
    lance = _num(maior.get('f_lance')) if (maior and mesmo) else None
    titulo, ano = titulo_padrao(s.get('descricao')) if mesmo else ('', '')
    d = p.get('detalhe') or {}
    if mesmo and d.get('marca') and d.get('modelo'):
        marca = d['marca'].upper()
        titulo = f"{MARCAS.get(marca, marca)}/{d['modelo'].upper()}"
        if d.get('ano_fabricacao') and d.get('ano_modelo'): ano = f"{d['ano_fabricacao']}/{d['ano_modelo']}"
    return dict(lote=n, lance=lance, inicial=None if lance else (_num(s.get('vl_lanceinicial')) if mesmo else None),
                fase=normaliza_fase(FASE_ST_LOTE.get(str(s.get('st_lote') or '').strip(), '')) if mesmo else '', titulo=titulo, ano=ano, ref=s.get('lote_id_aovivo') or s.get('lote_id'),
                total_site=_num(maior.get('total')) if (maior and mesmo) else None, quando=time.time())


class Sodre:
    """porta Leiloeiro para a Sodré Santoro (dados empurrados pela ponte do Chrome; nenhuma consulta ao site)."""
    nome = 'sodre'
    titulo = 'Sodré Santoro'
    taxa_padrao = None              # a taxa vem do site (no lance) ou da ficha
    tela_no_site = True
    pela_ponte = True               # o painel não consulta o site: espera a ponte
    validade = 12                   # s sem dado novo da ponte = "dados parados"

    def __init__(self, pasta_fontes=None, pasta_dados=None):
        self.pasta, self.pasta_dados = pasta_fontes, pasta_dados
        self._trava = threading.Lock()
        self._mem = {}              # código -> {'leitura', 'quando', 'video', 'lotes': {n: {...}}, 'fichas': {n: {...}}, 'ids': {n: lote_id}}

    # ---------- o que a ponte manda ----------
    def receber(self, cod, xml, video=None):
        """guarda o que o telão recebeu. -> (leitura, lote completo ou None)."""
        p = ler_xml(xml)
        r = leitura(p)
        s = p['status']
        with self._trava:
            m = self._carregar(cod)          # parte da lista já salva: o telão só acrescenta (antes apagava os lotes coletados)
            m['ids'].update({x['nu']: x['lote_id'] for x in p['lotes']})
            m.update(leitura=r, quando=time.time())
            if video: m['video'] = video
            lote = None
            if r.get('lote') and r.get('titulo'):
                lote = dict(lote=r['lote'], titulo=r['titulo'], ano=r['ano'], ref=r['ref'], status=r['fase'] or 'EM PREGÃO',
                            valor=r['lance'] or r['inicial'] or 0, tem_lance=bool(r['lance']))
                fic = ler_ficha(s.get('desc_lote'), s.get('nm_info_taxa'), p.get('detalhe'))
                if fic.get('km'): lote['km'] = fic['km']
                if fic.get('taxa'): lote['taxa'] = fic['taxa']
                lote['ficha'] = {k: fic.get(k) for k in ('obs', 'defeitos', 'documento', 'patio', 'km', 'taxa')}   # já entra na 1ª análise
                m['lotes'][r['lote']] = lote; m['fichas'][r['lote']] = dict(fic, texto=s.get('desc_lote') or '')
                self._salvar(cod, m)
        return r, lote

    def _salvar(self, cod, m):
        if not self.pasta: return
        try: json.dump({'lotes': m['lotes'], 'fichas': m['fichas']}, open(os.path.join(self.pasta, f'lista_sodre_{cod}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        except OSError: pass

    def _carregar(self, cod):
        m = self._mem.setdefault(str(cod), {'lotes': {}, 'fichas': {}, 'ids': {}})
        if not m['lotes'] and self.pasta:
            arq = os.path.join(self.pasta, f'lista_sodre_{cod}.json')
            if os.path.exists(arq):
                d = json.load(open(arq, encoding='utf-8'))
                m['lotes'] = {int(k): v for k, v in d.get('lotes', {}).items()}; m['fichas'] = {int(k): v for k, v in d.get('fichas', {}).items()}
        return m

    def _planilha(self, cod):
        """lotes deste leilão coletados para a planilha (dados/sodre.json) — com título, ano, km e taxa."""
        arq = os.path.join(self.pasta_dados or '', 'sodre.json')
        if not self.pasta_dados or not os.path.exists(arq): return {}
        out = {}
        for x in json.load(open(arq, encoding='utf-8')):
            if str(x.get('a')) != str(cod) or not str(x.get('n', '')).isdigit(): continue      # lote 'a definir' ainda não tem número
            tit, ano = titulo_padrao(f"{x['t']} {x['y'][2:4]}/{x['y'][7:9]}")
            out[int(x['n'])] = dict(lote=int(x['n']), titulo=tit, ano=x['y'], ref=str(x['lid']), status='ABERTO', valor=x.get('v') or 0,
                                    tem_lance=bool(x.get('lb')), km=x.get('km'), taxa=(x.get('dep') or 0) + (x.get('log') or 0) or None)
        return out

    def numeros(self, cod):
        """{lote_id: nº do lote} que o telão informou (lote_list)."""
        return {str(v): k for k, v in self._carregar(cod)['ids'].items() if v}

    def renumerar(self, cod, de, para):
        with self._trava:
            m = self._carregar(cod)
            for k in ('lotes', 'fichas'):
                if de in m[k]: m[k][para] = dict(m[k].pop(de), **({'lote': para} if k == 'lotes' else {}))
            self._salvar(cod, m)

    # ---------- porta Leiloeiro ----------
    @staticmethod
    def reconhece(link):
        m = RX_LINK.search(link or '')
        return m.group(1) if m else None

    def evento(self, cod):
        m = self._carregar(cod)
        return dict(codigo=cod, nome=f'Sodré {cod}', data=None, total=len(m['ids']) or None)

    def tela(self, cod):
        m = self._carregar(cod)
        if not m.get('leitura'): return {'erro': 'esperando a ponte do Chrome (abra o telão da Sodré no Chrome com a ponte instalada)'}
        return dict(m['leitura'], transmissao=m.get('video'), evento_em_disputa=True)

    def ultima_vez(self, cod):
        return (self._mem.get(str(cod)) or {}).get('quando')

    def lista(self, cod):
        m = self._carregar(cod)
        lotes = dict(self._planilha(cod)); lotes.update(m['lotes'])
        return lotes, None if lotes else 'a Sodré não deixa o painel ler a lista: os lotes chegam pela ponte, conforme aparecem no telão'

    def lista_offline(self, cod, offline=False):
        return self.lista(cod)

    def lance_vivo(self, cod, n):
        return 0.0, None

    def link_lote(self, cod, n, ref=None):
        return f'https://leilao.sodresantoro.com.br/leilao/{cod}/lote/{ref}/' if ref else TELAO.format(cod=cod)

    def link_ao_vivo(self, cod):
        return TELAO.format(cod=cod)

    def ficha_texto(self, cod, n, ref=None):
        f = self._carregar(cod)['fichas'].get(int(n))
        pg = self.paginas(cod).get(str(int(n)))
        if not f and not pg: raise RuntimeError('a ficha deste lote chega pela ponte quando ele aparece no telão da Sodré')
        txt = (f or {}).get('texto') or ''
        if pg:
            quando = time.strftime('%d/%m %H:%M', time.localtime(pg['quando']))
            txt += f"\n\n[Página do lote no site da Sodré, lida em {quando}]\n{pg['texto']}"
        return txt

    # ---------- página do lote lida pela ponte (botão Refazer da análise profunda) ----------
    def _arq_paginas(self, cod):
        return os.path.join(self.pasta, f'sodre_paginas_{cod}.json') if self.pasta else None

    def paginas(self, cod):
        arq = self._arq_paginas(cod)
        if not arq or not os.path.exists(arq): return {}
        try: return json.load(open(arq, encoding='utf-8'))
        except (OSError, ValueError): return {}

    def salvar_pagina(self, cod, n, texto):
        """guarda o texto da página do lote (separado da lista, que o telão regrava)."""
        with self._trava:
            d = self.paginas(cod)
            d[str(int(n))] = {'texto': str(texto)[:20000], 'quando': time.time()}
            arq = self._arq_paginas(cod)
            if arq: json.dump(d, open(arq, 'w', encoding='utf-8'), ensure_ascii=False)

    def ficha(self, cod, n, ref=None):
        f = self._carregar(cod)['fichas'].get(int(n))
        if not f: raise RuntimeError('a ficha deste lote chega pela ponte quando ele aparece no telão da Sodré')
        return {k: v for k, v in f.items() if k != 'texto'}

    def consultas_ultimo_minuto(self):
        return 0                    # o painel nunca consulta a Sodré
