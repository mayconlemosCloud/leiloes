"""Site da Freitas Leiloeiro — SEMPRE devagar: o site bloqueia o IP (403) com excesso.
Toda chamada passa por `pegar`: no máximo LIMITE_MIN consultas por minuto e pausa de 5 min após 403/429.
Só páginas públicas; nada de login, nada de lance. Mesma leitura do painel (app/infra/freitas.py)."""
import html
import re
import threading
import time
import urllib.request
from collections import deque

BASE = 'https://www.freitasleiloeiro.com.br/Leiloes/'
URL_LISTA = (BASE + 'ListarLotes?LeilaoId={id}&Nome=&Lote=&Categoria=1&TipoLoteId=0&FaixaValor=0&Condicao='
             '&PatioId=0&AnoModeloMin=0&AnoModeloMax=0&ArCondicionado=false&DirecaoAssistida=false&Tag=&ClienteSclId=0&PageNumber=1&TopRows=1000')
URL_LOTE = BASE + 'LoteDetalhes?leilaoId={leilao}&loteNumero={lote}'
LIMITE_MIN = 15


class Bloqueado(Exception):
    pass


_feitas, _trava = deque(), threading.Lock()
_bloqueado = {'ate': 0.0}


def pegar(url, esperar=120, abrir=urllib.request.urlopen):
    """espera a vez (até `esperar` s) quando o limite do minuto está cheio."""
    limite = time.time() + esperar
    while True:
        with _trava:
            agora = time.time()
            if agora < _bloqueado['ate']:
                raise Bloqueado(f'o site bloqueou; pausado por mais {int(_bloqueado["ate"] - agora)} s')
            while _feitas and agora - _feitas[0] > 60:
                _feitas.popleft()
            if len(_feitas) < LIMITE_MIN:
                _feitas.append(agora)
                break
            livre_em = _feitas[0] + 60.5
        if livre_em > limite:
            raise Bloqueado('limite de consultas por minuto')
        time.sleep(max(0.5, livre_em - time.time()))
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        return abrir(req, timeout=20).read().decode('utf-8', 'ignore')
    except Exception as e:
        if '403' in str(e) or '429' in str(e):
            _bloqueado['ate'] = time.time() + 300
        raise


# ---------------- leitura das páginas (puro, testável) ----------------
# "tempered" (?!...): um lote fora do padrão nunca rouba o valor do lote seguinte
_N = r'(?:(?! \d{3} \d\d/\d\d/\d{4} ).)'
RX = re.compile(r'(?<!\d)(\d{3}) (\d\d/\d\d/\d{4}) (\d\d:\d\d) (' + _N + r'+?), (\d\d)/(\d\d), ' + _N +
                r'*? R\$ ([\d.,]+) (Maior lance|Lance Inicial) (\S+) (' + _N + r'+?) *(?= \d{3} \d\d/\d\d/\d{4}|$)')
RX_DATA = re.compile(r'(?<!\d)\d{3} \d\d/\d\d/\d{4} \d\d:\d\d ')
FIM_OBS = r'/?\s*(A CONCRETIZAÇÃO DA ARREMATAÇÃO|VE[IÍ]CULO VENDIDO NO ESTADO|CORRERÃO P/C DO COMPRADOR)'


def _texto(h):
    h = re.sub(r'<(script|style).*?</\1>', ' ', h, flags=re.S | re.I)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))


def _valor(s):
    return float(s.replace('.', '').replace(',', '.'))


def ler_lista(h):
    """HTML da lista do leilão -> ({nº: lote}, aviso|None)."""
    t = _texto(h)
    lotes = {}
    for m in RX.finditer(t):
        n = int(m.group(1))
        lotes[n] = dict(lote=n, titulo=m.group(4), ano=f'20{m.group(5)}/20{m.group(6)}', data=m.group(2), hora=m.group(3),
                        valor=_valor(m.group(7)), tem_lance=m.group(8) == 'Maior lance', status=m.group(10).strip().upper())
    total = len(RX_DATA.findall(t))
    return lotes, (f'{total - len(lotes)} lote(s) da lista não foram lidos' if total > len(lotes) else None)


def documento(obs):
    """problemas de documento escritos nas observações -> 'Normal' ou a lista."""
    u = (obs or '').upper()
    m = re.search(r'(\d+) DIAS ÚTEIS', u)
    prazo = f'{m.group(1)} dias úteis' if m and 'DOC' in u else \
        'Retirada após 7 dias úteis' if re.search(r'RETIRADA SÓ 7|SOMENTE SERÃO LIBERADOS|RETIRADA 7 DIAS', u) else None
    probs = [x for x, rx in (('sinistro', r'SINISTRO'), ('remarcação de chassi', r'REMARCA'), ('débitos', r'D[ÉE]BITO'),
                             ('restrição', r'RESTRI[ÇC][ÃA]O'), ('alteração no documento', r'ALTERAÇÃO NO DOCUMENTO'),
                             ('roubo/furto recuperado', r'ROUBO|FURTO'), ('cor diferente do documento', r'COR DO VE[IÍ]CULO DIVER'),
                             ('motor diferente do documento', r'MOTOR INSTALADO N[ÃA]O PERTENCE|MOTOR N[ÃA]O ORIGINAL'),
                             ('kit GNV sem certificado', r'GNV SEM CERTIFICADO')) if re.search(rx, u)]
    return ', '.join(([prazo] if prazo else []) + probs) or 'Normal'


def ler_ficha(texto):
    """texto (ou HTML) da página do lote -> {obs, defeitos, taxa, patio, km, documento, combustivel}. Cada campo pode faltar (None)."""
    t = _texto(texto or '')                     # mesma limpeza do painel: a observação fica depois do comentário do Razor
    m = re.search(r'Model\.Observacao[^>]*-->\s*(.*)', t)
    obs = re.split(FIM_OBS, m.group(1) if m else '', maxsplit=1)[0].strip(' /')
    desc = re.search(r'Descrição completa:\s*(.*?)(?:Visitação Virtual|Informações importantes)', t)
    vals = [_valor(v) for v in re.findall(r'(?:Despesas operacionais|Log[ií]stica|Taxa)[^$]{0,40}?R\$\s*([\d.]+,\d\d)', t, re.I)]
    mp = re.search(r'Visitação/Retirada:.*?-\s*([A-ZÀ-Ú .\']+/[A-Z]{2})\b', t)
    base = f'{desc.group(1) if desc else ""} {obs}'
    mk = re.search(r'(\d{1,3}(?:\.\d{3})+|\d{4,6})\s*KM\b', base, re.I) or re.search(r'\bKM[:\s]+(\d{1,3}(?:\.\d{3})+|\d{4,6})', base, re.I)
    mc = re.search(r'Combust[íi]vel:\s*([A-Za-zÀ-ú/]+)', t)
    return dict(obs=obs, defeitos=obs or None, taxa=sum(vals) if vals else None,
                patio=mp.group(1).strip().title().replace('/Sp', '/SP') if mp else None,
                km=float(mk.group(1).replace('.', '')) if mk else None, documento=documento(obs),
                combustivel=mc.group(1) if mc else None)


def lista(codigo):
    return ler_lista(pegar(URL_LISTA.format(id=codigo)))


def ficha(codigo, lote):
    return ler_ficha(pegar(URL_LOTE.format(leilao=codigo, lote=lote)))


def link_lote(codigo, lote):
    return URL_LOTE.format(leilao=codigo, lote=lote)
