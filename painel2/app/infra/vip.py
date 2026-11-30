"""Site da VIP Leilões (adaptador da porta Leiloeiro).
Diferente da Freitas, a VIP mostra a disputa no próprio site: o JSON `ObterDadosTela` (o mesmo que a página deles consulta a
cada 4 s) traz o lote em disputa, a situação ("Dou-lhe duas"), o lance e o link da transmissão. Então, na VIP, a "tela" que
o painel segue é esse JSON — nada de OCR.
- lista de lotes: POST paginado (12 por página) em /evento/detalhes/<código>?handler=pesquisar
- ficha: página /evento/anuncio/<uri> (observações, km, procedência); taxa: R$ 1.900 do edital (não vem por lote)
Sempre devagar: no mínimo INTERVALO s entre consultas, pausa de 5 min após 403/429.
"""
import html, http.cookiejar, json, os, re, threading, time, urllib.parse, urllib.request
from ..dominio import ficha as regras_ficha
from ..dominio.tela import normaliza_fase

BASE = 'https://www.vipleiloes.com.br'
INTERVALO = 2.5            # s entre consultas (≤ 24/min; a própria página deles consulta a cada 4 s)
TAXA_EDITAL = 1900.0
MARCAS = {'VOLKSWAGEN': 'VW', 'LAND ROVER': 'LR', 'MERCEDES-BENZ': 'M.BENZ', 'MERCEDES BENZ': 'M.BENZ', 'CAOA CHERY': 'CAOACHERY',
          'CHERY': 'CHERY', 'GM': 'CHEV', 'MITSUBISHI': 'MMC', 'KIA MOTORS': 'KIA'}
RX_CODIGO = re.compile(r'vipleiloes\.com\.br/(?:eventoonline/index|evento/detalhes|evento/disputa|eventoonline)/([A-Za-z0-9]+)', re.I)

class Bloqueado(Exception): pass


def _txt(h):
    h = re.sub(r'<(script|style).*?</\1>', ' ', h, flags=re.S | re.I)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))).strip()

def _valor(s):
    m = re.search(r'([\d.]+,\d\d)', s or '')
    return float(m.group(1).replace('.', '').replace(',', '.')) if m else 0.0

def titulo_padrao(alt):
    """'VOLVO - XC60 3.0TDYNAMIC' -> 'VOLVO/XC60 3.0TDYNAMIC' (mesmo formato da Freitas: a busca da FIPE entende)."""
    m = re.match(r'\s*(.+?)\s+-\s+(.+)', alt or '')
    if not m: return (alt or '').strip().upper()
    marca = m.group(1).strip().upper()
    return f'{MARCAS.get(marca, marca)}/{m.group(2).strip().upper()}'

def ler_cartoes(h):
    """HTML de uma página da lista -> {lote: {...}} (só o que interessa ao painel)."""
    out = {}
    for c in re.split(r'<div class="card card-lel card-anuncio', h)[1:]:
        n = re.search(r'<strong>Lote:</strong>\s*(\d+)', c)
        if not n: continue
        uri = re.search(r'href="/evento/anuncio/([^"]+)"', c)
        alt = re.search(r'<img[^>]*class="card-img-top[^"]*"[^>]*alt="([^"]*)"', c)
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', c, re.S)
        ano = re.search(r'(\d{4}/\d{4})', _txt(h3.group(1)) if h3 else '')
        sit = re.search(r'<span class="situacao">(.*?)</span>', c, re.S)
        lances = re.search(r'(\d+)\s+Lances?', _txt(c))
        valor = re.search(r'class="valor-atual">(.*?)</span>', c, re.S)
        km = re.search(r'<span>([\d.]+)\s*Km</span>', c)
        titulo = titulo_padrao(html.unescape(alt.group(1)) if alt else (_txt(h3.group(1)) if h3 else ''))
        out[int(n.group(1))] = dict(lote=int(n.group(1)), titulo=titulo, ano=ano.group(1) if ano else '', ref=uri.group(1) if uri else None,
                                    status=_txt(sit.group(1)).upper() if sit else '', valor=_valor(valor.group(1) if valor else ''),
                                    tem_lance=bool(lances and int(lances.group(1)) > 0), km=float(km.group(1).replace('.', '')) if km else None)
    return out

def ler_tela(d):
    """JSON ObterDadosTela -> leitura no mesmo formato da leitura de tela por OCR (o card usa a mesma regra)."""
    if not d or not d.get('anuncioNumero'): return {'erro': 'nenhum lote em disputa agora'}
    n_ofertas = d.get('ofertaQuantidade') or 0
    valor = d.get('ofertaAtual')
    return dict(lote=int(d['anuncioNumero']), lance=valor if n_ofertas else None, inicial=None if n_ofertas else valor,
                fase=normaliza_fase(d.get('anuncioSituacao')), titulo=titulo_padrao(d.get('anuncioTitulo')), ref=d.get('anuncioUriAmigavel'),
                evento_em_disputa=bool(d.get('eventoEmDisputa')), transmissao=d.get('transmissaoLink'), quando=time.time())

def ler_ficha(texto):
    """texto da página do lote -> {obs, defeitos, taxa, patio, km, documento}."""
    t = texto or ''
    obs = re.search(r'Observa[çc][õo]es\s+(.*?)\s+(?:Documentos|Acessar evento|$)', t)
    obs = obs.group(1).strip() if obs else ''
    km = re.search(r'\bKm\s+([\d.]+)', t)
    local = re.search(r'Localiza[çc][ãa]o\s+.*?,\s*([A-ZÀ-Ú][A-ZÀ-Ú .]+),\s*([A-Z]{2})\s*-\s*CEP', t)
    proc = re.search(r'Proced[êe]ncia\s+(.*?)\s+(?:Localiza|Final da placa|Comitente)', t)
    extra = ' / '.join(x for x in (obs, proc.group(1) if proc and re.search(r'sinistro|leil[ãa]o|monta', proc.group(1), re.I) else '') if x)
    return dict(obs=extra, defeitos=obs or 'Nada declarado além do padrão (vendido no estado)', taxa=TAXA_EDITAL,
                patio=f'{local.group(1).title()}/{local.group(2)}' if local else None,
                km=float(km.group(1).replace('.', '')) if km else None, documento=regras_ficha.documento(obs))


class Vip:
    """porta Leiloeiro para a VIP Leilões."""
    nome = 'vip'
    titulo = 'VIP Leilões'
    taxa_padrao = TAXA_EDITAL
    tela_no_site = True             # a disputa (lote/lance/fase) vem do site, não da imagem do vídeo

    def __init__(self, pasta_fontes=None):
        self.pasta = pasta_fontes
        self._op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self._op.addheaders = [('User-Agent', 'Mozilla/5.0')]
        self._trava = threading.Lock()
        self._ultima, self._bloqueado, self._feitas = 0.0, 0.0, []

    # ---------- rede (sempre devagar) ----------
    def _pegar(self, caminho, dados=None, xhr=False):
        with self._trava:
            agora = time.time()
            if agora < self._bloqueado: raise Bloqueado(f'site da VIP bloqueou; pausado por mais {int(self._bloqueado - agora)} s')
            espera = self._ultima + INTERVALO - agora
            if espera > 0: time.sleep(espera)
            self._ultima = time.time(); self._feitas = [x for x in self._feitas if self._ultima - x < 60] + [self._ultima]
        h = {'X-Requested-With': 'XMLHttpRequest'} if xhr else {}
        try:
            req = urllib.request.Request(BASE + caminho, data=dados, headers=h)
            return self._op.open(req, timeout=25).read().decode('utf-8', 'ignore')
        except Exception as e:
            if '403' in str(e) or '429' in str(e): self._bloqueado = time.time() + 300
            raise

    def consultas_ultimo_minuto(self):
        return sum(1 for x in self._feitas if time.time() - x <= 60)

    # ---------- porta Leiloeiro ----------
    @staticmethod
    def reconhece(link):
        m = RX_CODIGO.search(link or '')
        return m.group(1).lower() if m else None

    def evento(self, cod):
        """nome, data e situação do evento (para o assistente)."""
        h = self._pegar(f'/evento/detalhes/{cod}')
        tit = re.search(r'<title>(.*?)</title>', h, re.S)
        ini = re.search(r'In[íi]cio\s*(?:<[^>]+>\s*)*(\d\d/\d\d/\d{4})\s*(?:<[^>]+>\s*)*(\d\d:\d\d)?', h)
        total = re.search(r'(\d+)\s+resultados encontrados', h)
        nome = _txt(tit.group(1)).split('|')[0].strip() if tit else f'VIP {cod.upper()}'
        data = f'{ini.group(1)[6:]}-{ini.group(1)[3:5]}-{ini.group(1)[:2]}' if ini else None
        return dict(codigo=cod, nome=f'VIP {ini.group(1)[:5] if ini else ""} – {nome.replace("Leilão ", "")}'.replace('VIP  – ', 'VIP – '),
                    data=data, total=int(total.group(1)) if total else None)

    def lista(self, cod):
        h = self._pegar(f'/evento/detalhes/{cod}')
        form = re.search(r'<form[^>]*id="formPost".*?</form>', h, re.S)
        if not form: raise RuntimeError('a página do leilão da VIP mudou (sem formulário de lotes)')
        campos = [(html.unescape(n), html.unescape(v)) for n, v in re.findall(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', form.group(0))
                  if 'Caracteristicas' not in n]
        total = re.search(r'(\d+)\s+resultados encontrados', h)
        total = int(total.group(1)) if total else None
        lotes, pagina = {}, 1
        while pagina <= 60:
            r = self._pegar(f'/evento/detalhes/{cod}?SortOrder=DataInicio&pageNumber={pagina}&handler=pesquisar',
                            urllib.parse.urlencode(campos).encode(), xhr=True)
            novos = ler_cartoes(r)
            if not novos or set(novos) <= set(lotes): break
            lotes.update(novos); pagina += 1
            if total and len(lotes) >= total: break
        if self.pasta and lotes:
            json.dump(lotes, open(os.path.join(self.pasta, f'lista_vip_{cod}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        aviso = f'{total - len(lotes)} lote(s) da lista não foram lidos' if total and total > len(lotes) else None
        return lotes, aviso

    def lista_offline(self, cod, offline=False):
        cache = os.path.join(self.pasta, f'lista_vip_{cod}.json') if self.pasta else None
        if not offline:
            try: return self.lista(cod)
            except Exception as e:
                if not (cache and os.path.exists(cache)): return {}, f'site da VIP indisponível ({str(e)[:80]}) e sem lista salva'
        if not (cache and os.path.exists(cache)): return {}, 'sem lista salva'
        return {int(k): v for k, v in json.load(open(cache, encoding='utf-8')).items()}, None

    def tela(self, cod):
        """o que a página do leilão ao vivo mostra agora (lote em disputa, situação, lance, transmissão)."""
        r = self._pegar(f'/eventoonline/atualizacao?uriAmigavel={cod}&anuncioEmDisputaId=00000000-0000-0000-0000-000000000000&handler=ObterDadosTela', xhr=True)
        d = json.loads(r)
        if not d.get('success'): return {'erro': d.get('message') or 'a VIP não devolveu a tela'}
        return ler_tela(d.get('data'))

    def lance_vivo(self, cod, n):
        return 0.0, None            # na VIP o lance vem junto com a tela (tela())

    def link_lote(self, cod, n, ref=None):
        return f'{BASE}/evento/anuncio/{ref}' if ref else f'{BASE}/eventoonline/index/{cod}'

    def link_ao_vivo(self, cod):
        return f'{BASE}/eventoonline/index/{cod}'

    def ficha_texto(self, cod, n, ref=None):
        if not ref: raise RuntimeError('lote sem endereço na VIP (importe o leilão de novo)')
        return _txt(self._pegar(f'/evento/anuncio/{ref}'))[:8000]

    def ficha(self, cod, n, ref=None):
        return ler_ficha(self.ficha_texto(cod, n, ref))
