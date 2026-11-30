import urllib.request, re, html, json, os, concurrent.futures as cf
D = os.path.dirname(os.path.abspath(__file__))
AID = 8199
B = 'https://www.freitasleiloeiro.com.br'
def get(u):
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read().decode('utf-8', 'ignore')
        except Exception as e:
            err = e
    raise err
def txt(h):
    h = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', h, flags=re.S)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)))
def listar(tipo=1, cond=''):
    u = f'{B}/Leiloes/ListarLotes?LeilaoId={AID}&Nome=&Lote=&Categoria=1&TipoLoteId={tipo}&FaixaValor=0&Condicao={urllib.parse.quote(cond)}&PatioId=0&AnoModeloMin=0&AnoModeloMax=0&ArCondicionado=false&DirecaoAssistida=false&Tag=&ClienteSclId=0&PageNumber=1&TopRows=1000'
    t = txt(get(u)).replace("var staticsUri = 'https://cdn3.freitasleiloeiro.com.br';", '')
    out = {}
    for m in re.finditer(r'(\d{3}) \d\d/\d\d/\d{4} \d\d:\d\d (.+?), (\d\d)/(\d\d), PLACA: .*? R\$ ([\d.,]+) (Maior lance|Lance Inicial) (\w+) ([A-ZÃÇÕÉ ]+?)(?= \d{3} \d\d/| *$)', t):
        out[int(m.group(1))] = dict(lote=int(m.group(1)), tit=m.group(2), ano=f'20{m.group(3)}/20{m.group(4)}', valor=float(m.group(5).replace('.', '').replace(',', '.')),
                                   teve_lance=m.group(6) == 'Maior lance', comitente=m.group(7), status=m.group(8).strip())
    return out
import urllib.parse
todos = listar(1, '')
for cond in ['inteiros', 'pequena monta', 'media monta', 'sucatas']:
    for k in listar(1, cond):
        if k in todos: todos[k].setdefault('cond', cond)
print('passeio', len(todos))
def det(l):
    t = txt(get(f'{B}/Leiloes/LoteDetalhes?leilaoId={AID}&loteNumero={l}'))
    dep = re.search(r'Despesas operacionais no valor de R\$ ([\d.]+)', t)
    lg = re.search(r'Despesas de logística no valor de R\$ ([\d.]+)', t)
    obs = re.search(r'condições antes de participar do leilão: (.+?)(A CONCRETIZAÇÃO|VEICULO VENDIDO|VEÍCULO VENDIDO|R\$ [\d.,]+ (Lance Inicial|Maior lance))', t)
    ini = re.search(r'R\$ ([\d.,]+) Lance Inicial', t)
    o = (obs.group(1) if obs else '').replace('IPVA 2026 PAGO', '').strip(' /')
    return l, dict(desp=(int(dep.group(1).replace('.', '')) if dep else 2350) + (int(lg.group(1).replace('.', '')) if lg else 0),
                   obs=re.sub(r'\s+', ' ', o)[:260], lance_inicial=float(ini.group(1).replace('.', '').replace(',', '.')) if ini else None)
with cf.ThreadPoolExecutor(8) as ex:
    for l, d in ex.map(det, list(todos)):
        todos[l].update(d)
json.dump(list(todos.values()), open(os.path.join(D, 'bt_8199.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
from collections import Counter
print(Counter(v['status'] for v in todos.values())); print(Counter(v.get('cond') for v in todos.values()))
