"""Análise SEM IA (grátis): lê a ficha do lote da Freitas e aplica as mesmas regras da planilha v8
(categorias de defeito do build_v10.py e nota/opinião do opiniao.py, em leiloes/dados)."""
import os, re, sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(D, '..', 'dados'))

# categorias de defeito (iguais ao build_v10.py)
GRAVE = r'BIELA|QUEIMANDO|CABECOTE|CABEÇOTE|AGUA NO CARTER|ÁGUA NO CÁRTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|MOTOR DANIFICADO|BATENDO VALVULAS|MOTOR FALTANDO|SEM MOTOR'
ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|AMASSADO'
MEC = r'ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|HIDRÁULICO|ESCAPAMENTO|AIR BAG|AIRBAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL|INJEÇÃO|GRANIZO|FERRUGEM|ENFERRUJADO'
LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'
PERFIL = {'Grave (motor)': 'Desconto – Defeito grave ou estrutural', 'Estrutural': 'Desconto – Defeito grave ou estrutural',
          'Mecânico/elétrico': 'Desconto – Defeito mecânico/elétrico'}
FIM_OBS = r'/?\s*(A CONCRETIZAÇÃO DA ARREMATAÇÃO|VE[IÍ]CULO VENDIDO NO ESTADO|CORRERÃO P/C DO COMPRADOR)'

def categoria(obs):
    o = (obs or '').upper()
    if re.search(GRAVE, o): return 'Grave (motor)'
    if re.search(ESTR, o): return 'Estrutural'
    if re.search(MEC, o): return 'Mecânico/elétrico'
    if re.search(LEVE, o): return 'Leve'
    return 'Bom'

def perfil(obs, status='', titulo=''):
    cat = categoria(obs)
    u = f'{obs} {status} {titulo}'.upper()
    if cat in PERFIL and cat != 'Mecânico/elétrico': return cat, PERFIL[cat]
    if re.search(r'SINISTRO|BLIND|SUCATA', u): return cat, 'Desconto – Sinistro recuperado ou blindado'
    return cat, PERFIL.get(cat, 'Desconto – Carro limpo')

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
    import opiniao
    doc = opiniao.doc_prazo(obs)
    u = obs.upper()
    probs = [x for x, rx in (('sinistro', r'SINISTRO'), ('remarcação de chassi', r'REMARCA'), ('débitos', r'D[ÉE]BITO'),
                             ('restrição', r'RESTRI[ÇC][ÃA]O'), ('alteração no documento', r'ALTERAÇÃO NO DOCUMENTO')) if re.search(rx, u)]
    out['documento'] = ', '.join(([] if doc == 'Normal' else [doc]) + probs) or 'Normal'
    return out

def nota_opiniao(ficha, carro, ano, fipe=None, olx=None, olx_n=0):
    """nota 0–10 e opinião em palavras simples (mesmo texto da planilha)."""
    import opiniao
    r = dict(obs=ficha.get('obs') or '', cat=categoria(ficha.get('obs')), ano=ano, km=ficha.get('km'), fipe=fipe, olx=olx, olxn=olx_n or 0)
    nota, txt, liq, _ = opiniao.avaliar(r, 'Freitas', carro or '')
    return nota, txt, liq
