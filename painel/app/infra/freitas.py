"""Site da Freitas Leiloeiro (adaptador da porta Leiloeiro) — SEMPRE devagar: o site bloqueia o IP (403) com excesso.
Todas as chamadas passam por `pegar`, que garante no máximo LIMITE_MIN consultas por minuto e pausa 5 min após 403/429.
"""
import html, os, re, threading, time, urllib.request
from collections import deque
from datetime import datetime
from ..dominio import ficha as regras_ficha

BASE = 'https://www.freitasleiloeiro.com.br/Leiloes/'
URL_LISTA = (BASE + 'ListarLotes?LeilaoId={id}&Nome=&Lote=&Categoria=1&TipoLoteId=0&FaixaValor=0&Condicao='
             '&PatioId=0&AnoModeloMin=0&AnoModeloMax=0&ArCondicionado=false&DirecaoAssistida=false&Tag=&ClienteSclId=0&PageNumber=1&TopRows=1000')
LIMITE_MIN = 15
FINAIS = ('VENDIDO', 'CONDICIONAL', 'REPASSE', 'RETIRADO', 'SEM LICITANTE', 'BAIXA OFERTA')
CANAL = 'https://www.youtube.com/@freitasleiloeiro/streams'

class Bloqueado(Exception): pass

# o limite vale para o site inteiro (todas as instâncias juntas)
_feitas, _trava = deque(), threading.Lock()
_bloqueado = {'ate': 0.0}

def pegar(url, xhr=False, esperar=0):
    """esperar = até quantos segundos aguardar a vez quando o limite do minuto está cheio (análise espera; o ao vivo não)."""
    limite = time.time() + esperar
    while True:
        with _trava:
            agora = time.time()
            if agora < _bloqueado['ate']: raise Bloqueado(f'site bloqueou; pausado por mais {int(_bloqueado["ate"] - agora)} s')
            while _feitas and agora - _feitas[0] > 60: _feitas.popleft()
            if len(_feitas) < LIMITE_MIN: _feitas.append(agora); break
            livre_em = _feitas[0] + 60.5
        if livre_em > limite: raise Bloqueado('limite de consultas por minuto (modo leve)')
        time.sleep(max(0.5, livre_em - time.time()))
    h = {'User-Agent': 'Mozilla/5.0'}
    if xhr: h['X-Requested-With'] = 'XMLHttpRequest'
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20).read().decode('utf-8', 'ignore')
    except Exception as e:
        if '403' in str(e) or '429' in str(e): _bloqueado['ate'] = time.time() + 300
        raise

# ---------------- leitura das páginas (puro, testável) ----------------
# "tempered" (?!...): um lote fora do padrão nunca rouba o valor do lote seguinte
N = r'(?:(?! \d{3} \d\d/\d\d/\d{4} ).)'
RX = re.compile(r'(?<!\d)(\d{3}) (\d\d/\d\d/\d{4}) (\d\d:\d\d) (' + N + r'+?), (\d\d)/(\d\d), ' + N +
                r'*? R\$ ([\d.,]+) (Maior lance|Lance Inicial) (\S+) (' + N + r'+?) *(?= \d{3} \d\d/\d\d/\d{4}|$)')
RX_DATA = re.compile(r'(?<!\d)\d{3} \d\d/\d\d/\d{4} \d\d:\d\d ')
FIM_OBS = r'/?\s*(A CONCRETIZAÇÃO DA ARREMATAÇÃO|VE[IÍ]CULO VENDIDO NO ESTADO|CORRERÃO P/C DO COMPRADOR)'

def ler_lista(h):
    h = re.sub(r'<script.*?</script>', ' ', h, flags=re.S)
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))
    lotes = {}
    for m in RX.finditer(t):
        lotes[int(m.group(1))] = dict(lote=int(m.group(1)), titulo=m.group(4), ano=f'20{m.group(5)}/20{m.group(6)}', data=m.group(2),
                                      valor=float(m.group(7).replace('.', '').replace(',', '.')), tem_lance=m.group(8) == 'Maior lance',
                                      status=m.group(10).strip().upper())
    total = len(RX_DATA.findall(t))
    return lotes, (f'{total - len(lotes)} lote(s) da lista não foram lidos' if total > len(lotes) else None)

def _valor(s):
    return float(s.replace('.', '').replace(',', '.'))

def ler_ficha(texto):
    """texto da página do lote -> {obs, defeitos, taxa, patio, km, documento}. Cada campo pode faltar (fica None)."""
    t = texto or ''
    out = {}
    # observações específicas do lote (antes do texto padrão do edital)
    m = re.search(r'Model\.Observacao[^>]*-->\s*(.*)', t)
    obs = m.group(1) if m else ''
    obs = re.split(FIM_OBS, obs, maxsplit=1)[0].strip(' /')
    desc = re.search(r'Descrição completa:\s*(.*?)(?:Visitação Virtual|Informações importantes)', t)
    extra = re.search(r'Visitação Virtual\s*-->\s*(.*?)\s*Informações importantes', t)
    out['obs'] = ' / '.join(x for x in (obs, extra.group(1).strip() if extra else '') if x)
    out['defeitos'] = obs or 'Nada declarado além do padrão (vendido no estado, mecânica sem teste)'
    # taxa = despesas operacionais (+ logística) escritas na ficha
    vals = [_valor(v) for v in re.findall(r'(?:Despesas operacionais|Log[ií]stica|Taxa)[^$]{0,40}?R\$\s*([\d.]+,\d\d)', t, re.I)]
    out['taxa'] = sum(vals) if vals else None
    m = re.search(r'Visitação/Retirada:.*?-\s*([A-ZÀ-Ú .\']+/[A-Z]{2})\b', t)
    out['patio'] = m.group(1).strip().title().replace('/Sp', '/SP') if m else None
    m = re.search(r'(\d{1,3}(?:\.\d{3})+|\d{4,6})\s*KM\b', f'{desc.group(1) if desc else ""} {obs}', re.I) or \
        re.search(r'\bKM[:\s]+(\d{1,3}(?:\.\d{3})+|\d{4,6})', f'{desc.group(1) if desc else ""} {obs}', re.I)
    out['km'] = float(m.group(1).replace('.', '')) if m else None
    out['documento'] = regras_ficha.documento(obs)
    return out

MAX_FOTOS = 20
RX_FOTO = re.compile(r"""https://cdn3\.freitasleiloeiro\.com\.br/[^"'<> )]+/LT\d+_\d+\.jpe?g""", re.I)

def links_fotos(h):
    """fotos numeradas do lote (LT041_01.JPG...), sem repetir, na ordem."""
    return sorted(set(RX_FOTO.findall(h or '')))[:MAX_FOTOS]

def _texto_pagina(h, limite=6000):
    h = re.sub(r'<(script|style).*?</\1>', ' ', h, flags=re.S | re.I)
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))
    i = t.upper().find('LOTE')
    return t[max(0, i):][:limite]


class Freitas:
    """porta Leiloeiro para o site da Freitas."""
    nome = 'freitas'
    titulo = 'Freitas Leiloeiro'
    canal_video = CANAL
    taxa_padrao = None              # a taxa vem escrita na ficha de cada lote
    tela_no_site = False            # a disputa é lida na imagem do vídeo (OCR)

    @staticmethod
    def reconhece(link):
        m = re.search(r'freitasleiloeiro\.com\.br.*?leil[aã]oId=(\d+)', link or '', re.I)
        return int(m.group(1)) if m else None

    def __init__(self, pasta_fontes=None):
        self.pasta = pasta_fontes

    def lista(self, lid):
        return ler_lista(pegar(URL_LISTA.format(id=lid)))

    def lista_offline(self, lid, offline=False):
        """lista do site; guarda cópia em fontes/lista_<id>.html e usa a cópia se o site não responder (ou offline=True)."""
        cache = os.path.join(self.pasta, f'lista_{lid}.html') if self.pasta else None
        if not offline:
            try:
                h = pegar(URL_LISTA.format(id=lid))
                if cache: open(cache, 'w', encoding='utf-8').write(h)
                return ler_lista(h)
            except Exception as e:
                if not (cache and os.path.exists(cache)): return {}, f'site indisponível ({str(e)[:80]}) e sem lista salva'
        if not (cache and os.path.exists(cache)): return {}, 'sem lista salva'
        return ler_lista(open(cache, encoding='utf-8').read())

    def lance_vivo(self, lid, n):
        r = pegar(f'{BASE}RetornarMaiorLanceLote?leilaoId={lid}&loteNumero={n}&modeloRecebePropostas=False', True)
        v = re.search(r'hdMaiorLance" value="([\d.,]+)"', r)
        dt = re.search(r'(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)', r)
        ts = datetime.strptime(dt.group(1), '%d/%m/%Y %H:%M:%S').timestamp() if dt else None
        return (float(v.group(1).replace('.', '').replace(',', '.')) if v else 0.0), ts

    def lances_lote(self, lid, n):
        """últimos 5 lances do lote, com horário."""
        r = pegar(f'{BASE}ListarLancesLote?leilaoId={lid}&loteNumero={n}', True)
        out = [[datetime.strptime(dt, '%d/%m/%Y %H:%M:%S').timestamp(), float(v.replace('.', '').replace(',', '.'))]
               for v, dt in re.findall(r'<td>\s*R\$ ([\d.,]+)\s*</td>\s*<td>\s*(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)\s*</td>', r)]
        return sorted(out)

    def link_lote(self, lid, n, ref=None):
        return f'{BASE}LoteDetalhes?leilaoId={lid}&loteNumero={n}'

    def ficha_texto(self, lid, n, ref=None):
        """texto da página do lote (descrição, observações, pátio, documento) — 1 consulta."""
        return _texto_pagina(pegar(self.link_lote(lid, n), esperar=120))   # a análise espera a vez em vez de desistir

    def ficha(self, lid, n, ref=None):
        return ler_ficha(self.ficha_texto(lid, n))

    def fotos_do_lote(self, lid, n):
        """fotos do lote (abertas, sem login: a página as carrega à parte). -> [bytes]. Se o site recusar uma, para ali."""
        links = links_fotos(pegar(f'{BASE}ListarFotosLote?leilaoId={lid}&loteNumero={n}', True, esperar=120))
        out = []
        for url in links:
            try: out.append(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read())
            except Exception: break
            time.sleep(0.3)
        return out

    def consultas_ultimo_minuto(self):
        with _trava:
            return sum(1 for x in _feitas if time.time() - x <= 60)
