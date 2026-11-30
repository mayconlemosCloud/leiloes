"""Consultas ao site da Freitas — SEMPRE devagar: o site bloqueia o IP (403) com excesso de consultas.
Todas as chamadas passam por `pegar`, que garante no máximo LIMITE_MIN consultas por minuto e pausa após 403/429.
"""
import html, re, threading, time, urllib.request
from collections import deque
from datetime import datetime

BASE = 'https://www.freitasleiloeiro.com.br/Leiloes/'
URL_LISTA = (BASE + 'ListarLotes?LeilaoId={id}&Nome=&Lote=&Categoria=1&TipoLoteId=0&FaixaValor=0&Condicao='
             '&PatioId=0&AnoModeloMin=0&AnoModeloMax=0&ArCondicionado=false&DirecaoAssistida=false&Tag=&ClienteSclId=0&PageNumber=1&TopRows=1000')
LIMITE_MIN = 15
FINAIS = ('VENDIDO', 'CONDICIONAL', 'REPASSE', 'RETIRADO', 'SEM LICITANTE', 'BAIXA OFERTA')
final = lambda s: any(x in (s or '') for x in FINAIS)

_feitas, _trava = deque(), threading.Lock()
bloqueado_ate = 0.0

class Bloqueado(Exception): pass

def pegar(url, xhr=False):
    global bloqueado_ate
    with _trava:
        agora = time.time()
        if agora < bloqueado_ate: raise Bloqueado(f'site bloqueou; pausado por mais {int(bloqueado_ate - agora)} s')
        while _feitas and agora - _feitas[0] > 60: _feitas.popleft()
        if len(_feitas) >= LIMITE_MIN: raise Bloqueado('limite de consultas por minuto (modo leve)')
        _feitas.append(agora)
    h = {'User-Agent': 'Mozilla/5.0'}
    if xhr: h['X-Requested-With'] = 'XMLHttpRequest'
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20).read().decode('utf-8', 'ignore')
    except Exception as e:
        if '403' in str(e) or '429' in str(e): bloqueado_ate = time.time() + 300
        raise

def consultas_ultimo_minuto():
    with _trava:
        return sum(1 for x in _feitas if time.time() - x <= 60)

# "tempered" (?!...): um lote fora do padrão nunca rouba o valor do lote seguinte
N = r'(?:(?! \d{3} \d\d/\d\d/\d{4} ).)'
RX = re.compile(r'(?<!\d)(\d{3}) (\d\d/\d\d/\d{4}) (\d\d:\d\d) (' + N + r'+?), (\d\d)/(\d\d), ' + N +
                r'*? R\$ ([\d.,]+) (Maior lance|Lance Inicial) (\S+) (' + N + r'+?) *(?= \d{3} \d\d/\d\d/\d{4}|$)')
RX_DATA = re.compile(r'(?<!\d)\d{3} \d\d/\d\d/\d{4} \d\d:\d\d ')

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

def lista(lid):
    return ler_lista(pegar(URL_LISTA.format(id=lid)))

def lance_vivo(lid, n):
    r = pegar(f'{BASE}RetornarMaiorLanceLote?leilaoId={lid}&loteNumero={n}&modeloRecebePropostas=False', True)
    v = re.search(r'hdMaiorLance" value="([\d.,]+)"', r)
    dt = re.search(r'(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)', r)
    ts = datetime.strptime(dt.group(1), '%d/%m/%Y %H:%M:%S').timestamp() if dt else None
    return (float(v.group(1).replace('.', '').replace(',', '.')) if v else 0.0), ts

def lances_lote(lid, n):
    """últimos 5 lances do lote, com horário (para a reprise)."""
    r = pegar(f'{BASE}ListarLancesLote?leilaoId={lid}&loteNumero={n}', True)
    out = []
    for v, dt in re.findall(r'<td>\s*R\$ ([\d.,]+)\s*</td>\s*<td>\s*(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)\s*</td>', r):
        out.append([datetime.strptime(dt, '%d/%m/%Y %H:%M:%S').timestamp(), float(v.replace('.', '').replace(',', '.'))])
    return sorted(out)

def link_lote(lid, n):
    return f'{BASE}LoteDetalhes?leilaoId={lid}&loteNumero={n}'

def detalhes(lid, n):
    """texto da página do lote (descrição, observações, pátio, documento) — 1 consulta."""
    h = pegar(link_lote(lid, n))
    h = re.sub(r'<(script|style).*?</\1>', ' ', h, flags=re.S | re.I)
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))
    i = t.upper().find('LOTE')
    return t[max(0, i):][:6000]
