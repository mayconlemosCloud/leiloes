"""ANÁLISE DE CADA LOTE — mesmas colunas e mesmas contas da planilha leiloes_por_leiloeiro_v8.xlsx (aba Freitas + Premissas).
Fica no SQLite (tabela `analise_lote`), SEMPRE presa ao nº do leilão: um lote só pode ser gravado se existir NAQUELE leilão
(lista oficial do site), assim a IA nunca mistura carros de outros leilões.

Quem preenche (pelo CRUD /api/analise): a IA ou a importação. Os LANCES nunca são digitados: o banco calcula pela regra:
  desconto total  = desconto do perfil + ajuste dos chineses   (ou o "desconto_total" escrito à mão)
  valor de leilão = FIPE × (1 − desconto total)                (sem FIPE: mediana da OLX)
  lance máximo    = (valor de leilão − taxa − outros custos) / 1,05
  lance bom = 70% do máximo · lance médio = 85% · apertado até 100% · acima = passou
  Frete, transferência e reparo NUNCA entram.
"""
import json, re, time
import db

PREMISSAS = {   # aba "Premissas" da planilha
    'perfis': {'Desconto – Carro limpo': 0.20, 'Desconto – Defeito mecânico/elétrico': 0.30,
               'Desconto – Sinistro recuperado ou blindado': 0.35, 'Desconto – Defeito grave ou estrutural': 0.40},
    'comissao': 0.05, 'outros_custos': 0.0, 'fase_bom': 0.70, 'fase_medio': 0.85,
    'chines': {'Alta': 0.05, 'Média': 0.02, 'Baixa': 0.0}, 'chines_caindo': 0.03,
    'taxa_padrao': 2350.0, 'min_anuncios_olx': 10,
}
PERFIL_PADRAO = 'Desconto – Carro limpo'

# coluna do banco -> (título na planilha, tipo, explicação para a IA)
CAMPOS = {
    'carro':             ('Carro', 'texto', 'nome curto e claro, ex.: "Jeep Compass Longitude T270 1.3 automático"'),
    'tipo':              ('Tipo', 'texto', 'Passeio, SUV, Caminhonete, Moto ou Caminhão'),
    'ano':               ('Ano', 'texto', 'ano fabricação/modelo, ex.: 2024/2025'),
    'km':                ('KM', 'numero', 'quilometragem da ficha do lote (vazio se não informada)'),
    'leilao_data':       ('Leilão (data e hora)', 'texto', 'ex.: 30/11 10h – Exclusivo Bradesco'),
    'nota':              ('Nota (0 a 10)', 'numero', 'defeitos declarados, km, idade, revenda e documento; não depende do lance'),
    'opiniao':           ('Minha opinião', 'texto', '2-3 frases simples: vale disputar? por quê? em que faixa de lance?'),
    'fipe':              ('FIPE (R$)', 'numero', 'valor da tabela FIPE oficial (veiculos.fipe.org.br) do mês'),
    'modelo_fipe':       ('Modelo FIPE usado (para conferir)', 'texto', 'versão exata usada na FIPE'),
    'olx_mediana':       ('Mercado OLX – mediana dos anúncios (R$)', 'numero', 'mediana dos anúncios em SP, mesmo modelo e ano'),
    'olx_n':             ('Nº anúncios OLX', 'numero', 'quantos anúncios entraram na mediana'),
    'olx_exemplo':       ('Exemplo de anúncio na OLX', 'texto', 'ex.: "R$ 149.990 · 23.194 km"'),
    'olx_link':          ('Link do exemplo OLX', 'texto', 'link de um anúncio parecido'),
    'revenda':           ('Revenda', 'texto', 'Alta, Média ou Baixa'),
    'defeitos':          ('Defeitos declarados pelo leiloeiro', 'texto', 'copiar/resumir da ficha do lote'),
    'gravidade':         ('Gravidade do defeito', 'texto', 'Bom, Leve, Mecânico/elétrico, Estrutural ou Grave (motor)'),
    'documento':         ('Documento', 'texto', 'Normal, ou o problema (sinistro, remarcado, débitos, prazo...)'),
    'patio':             ('Pátio', 'texto', 'cidade/UF do pátio'),
    'taxa':              ('Taxa do lote (R$)', 'numero', 'valor ESCRITO NA FICHA do lote (despesas operacionais + logística)'),
    'outros_custos':     ('Outros custos adm. (R$)', 'numero', 'normalmente 0'),
    'perfil_desconto':   ('Perfil de desconto', 'texto', 'um de: ' + ' | '.join(PREMISSAS['perfis'])),
    'exposicao_chineses':('Exposição aos chineses', 'texto', 'Alta, Média ou Baixa'),
    'ja_caindo':         ('Já está caindo?', 'texto', 'Sim se FIPE caiu 5%+ em 6 meses, 0 km caiu 4%+ ou usado vale 88%+ do 0 km'),
    'chineses_texto':    ('Carros chineses e mercado', 'texto', 'explicação curta'),
    'desconto_total':    ('Desconto total do carro (%) – pode editar', 'numero', 'deixe vazio: o banco calcula perfil + chineses'),
}
CALCULADOS = ['ajuste_chines', 'desconto_aplicado', 'valor_leilao', 'olx_menos_desconto', 'lance_maximo', 'lance_bom', 'lance_medio']

ESQUEMA = 'CREATE TABLE IF NOT EXISTS analise_lote (leilao INTEGER NOT NULL, lote INTEGER NOT NULL, ' + \
    ', '.join(f'{c} {"REAL" if t == "numero" else "TEXT"}' for c, (_, t, _) in CAMPOS.items()) + \
    ', ' + ', '.join(f'{c} REAL' for c in CALCULADOS) + \
    ', origem TEXT, aviso TEXT, autor TEXT, atualizado REAL, PRIMARY KEY (leilao, lote))'

class Invalido(ValueError): pass

def _tabela():
    c = db.con()
    c.execute(ESQUEMA)
    return c

def calcular(d):
    """aplica a regra da planilha. Recebe/devolve um dict com as colunas."""
    p = PREMISSAS
    d = dict(d)
    perfil = d.get('perfil_desconto') or PERFIL_PADRAO
    if perfil not in p['perfis']: perfil = PERFIL_PADRAO
    d['perfil_desconto'] = perfil
    exp = d.get('exposicao_chineses') or 'Baixa'
    aj = p['chines'].get(exp, 0.0) + (p['chines_caindo'] if (d.get('ja_caindo') or '').lower().startswith('s') else 0.0)
    d['ajuste_chines'] = aj
    desc = d.get('desconto_total')
    if desc is not None and desc > 1: desc = desc / 100
    d['desconto_aplicado'] = desc if desc is not None else p['perfis'][perfil] + aj
    taxa = d.get('taxa') if d.get('taxa') is not None else p['taxa_padrao']
    outros = d.get('outros_custos') or p['outros_custos']
    base = d.get('fipe') or (d.get('olx_mediana') if (d.get('olx_n') or 0) >= 1 else None)
    if base:
        d['valor_leilao'] = round(base * (1 - d['desconto_aplicado']), 2)
        mx = max(0.0, (d['valor_leilao'] - taxa - outros) / (1 + p['comissao']))
        d.update(lance_maximo=round(mx), lance_bom=round(mx * p['fase_bom']), lance_medio=round(mx * p['fase_medio']))
    else:
        d.update(valor_leilao=None, lance_maximo=None, lance_bom=None, lance_medio=None)
    d['olx_menos_desconto'] = round(d['olx_mediana'] * (1 - d['desconto_aplicado'])) if d.get('olx_mediana') else None
    return d

def numero(v):
    """texto -> número, do jeito que pessoas e IAs escrevem: '85.000 km' -> 85000 · 'R$ 2.350,00' -> 2350 · '20%' -> 20 ·
    '0,20' -> 0.2 · '85 mil' -> 85000 · 'não informado' -> None. Nunca levanta erro."""
    if v is None or isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    t = str(v).strip().lower()
    mil = bool(re.search(r'\d\s*mil\b', t))
    m = re.search(r'-?\d[\d.,]*', t)
    if not m: return None
    n = m.group(0).rstrip('.,')
    if ',' in n and '.' in n: n = n.replace('.', '').replace(',', '.')          # 2.350,50
    elif ',' in n: n = n.replace(',', '.') if len(n.split(',')[-1]) != 3 else n.replace(',', '')   # 0,20 · 85,000
    elif n.count('.') > 1 or (n.count('.') == 1 and len(n.split('.')[-1]) == 3 and not n.startswith('0')): n = n.replace('.', '')  # 85.000
    try: x = float(n)
    except ValueError: return None
    return x * 1000 if mil and x < 1000 else x

def _limpar(dados, tolerante=False):
    """valida os campos. tolerante=True (IA/importação): nada trava — o que não der para ler fica vazio e vira aviso."""
    out, erros, avisos = {}, [], []
    for k, v in (dados or {}).items():
        if k not in CAMPOS:
            if k in CALCULADOS or k in ('leilao', 'lote'): continue
            (avisos if tolerante else erros).append(f'campo desconhecido ignorado: {k}'); continue
        if v in ('', None): out[k] = None; continue
        if CAMPOS[k][1] == 'numero':
            x = numero(v)
            if x is None:
                if tolerante:
                    out[k] = None
                    if not re.search(r'n[aã]o (informad|consta|declarad)|sem inform', str(v), re.I): avisos.append(f'{CAMPOS[k][0]}: "{str(v)[:40]}" não é número (ficou vazio)')
                    continue
                erros.append(f'{CAMPOS[k][0]} precisa ser número'); continue
            v = x
        else: v = str(v).strip()[:2000]
        out[k] = v
    n = out.get('nota')
    if n is not None and not 0 <= n <= 10:
        if tolerante: out['nota'] = min(10.0, max(0.0, n)); avisos.append('nota ajustada para 0–10')
        else: erros.append('nota vai de 0 a 10')
    if erros: raise Invalido('; '.join(erros))
    return out, avisos

# ---------------- CRUD ----------------
def ler(leilao, lote=None):
    c = _tabela()
    if lote is None:
        return [dict(r) for r in c.execute('SELECT * FROM analise_lote WHERE leilao=? ORDER BY lote', (leilao,))]
    r = c.execute('SELECT * FROM analise_lote WHERE leilao=? AND lote=?', (leilao, lote)).fetchone()
    return dict(r) if r else None

def gravar(leilao, lote, dados, origem='ia', autor=None, substituir=False, aviso=None):
    """cria/atualiza a análise de UM lote DESTE leilão. Campos não enviados ficam como estavam (a menos que substituir=True)."""
    leilao, lote = int(leilao), int(lote)
    existe = db.con().execute('SELECT titulo, ano FROM lotes WHERE leilao=? AND lote=?', (leilao, lote)).fetchone()
    if not existe: raise Invalido(f'o lote {lote} não existe no leilão {leilao} (importe o leilão antes)')
    novo, avisos_campos = _limpar(dados, tolerante=origem != 'manual')
    if avisos_campos: aviso = '; '.join(filter(None, [aviso] + avisos_campos))
    atual = {} if substituir else (ler(leilao, lote) or {})
    d = {k: atual.get(k) for k in CAMPOS}
    d.update(novo)
    d.setdefault('ano', None); d['ano'] = d['ano'] or existe['ano']
    d = calcular(d)
    cols = list(CAMPOS) + CALCULADOS + ['origem', 'aviso', 'autor', 'atualizado']
    vals = [d.get(k) for k in CAMPOS] + [d.get(k) for k in CALCULADOS] + [origem, aviso, autor, time.time()]
    _tabela().execute(f'INSERT OR REPLACE INTO analise_lote (leilao, lote, {", ".join(cols)}) VALUES (?, ?, {", ".join("?" * len(cols))})',
                      [leilao, lote] + vals)
    return ler(leilao, lote)

def apagar(leilao, lote):
    return _tabela().execute('DELETE FROM analise_lote WHERE leilao=? AND lote=?', (int(leilao), int(lote))).rowcount

# ---------------- formato que o painel desenha ("faixa") ----------------
def faixa(r):
    if not r: return None
    f = dict(nome=r['carro'], tipo=r['tipo'], km=r['km'], nota=r['nota'], opiniao=r['opiniao'], fipe=r['fipe'], modelo_fipe=r['modelo_fipe'],
             olx=r['olx_mediana'], olx_n=r['olx_n'], olx_ex=r['olx_exemplo'], olx_link=r['olx_link'], revenda=r['revenda'],
             defeitos=r['defeitos'], defeito=r['defeitos'], documento=r['documento'], patio=r['patio'], taxa=r['taxa'] or PREMISSAS['taxa_padrao'],
             desconto=r['desconto_aplicado'], perfil=r['perfil_desconto'], chines=r['chineses_texto'], exposicao=r['exposicao_chineses'],
             caindo=r['ja_caindo'], gravidade=r['gravidade'], bom=r['lance_bom'], medio=r['lance_medio'], maximo=r['lance_maximo'],
             estimada=r['origem'] == 'fipe', ia=r['origem'] == 'ia', auto=r['origem'] == 'auto', origem=r['origem'])
    return {k: v for k, v in f.items() if v is not None}

def tabela(leilao):
    """todos os lotes do leilão (lista do site) com a linha de análise ao lado — para a página de conferência."""
    import fipe_est
    c = _tabela()
    out = []
    for r in c.execute("""SELECT l.lote AS n, l.titulo, l.ano AS ano_site, l.status, l.valor, l.tem_lance, a.*
                          FROM lotes l LEFT JOIN analise_lote a ON a.leilao=l.leilao AND a.lote=l.lote WHERE l.leilao=? ORDER BY l.lote""", (leilao,)):
        r = dict(r)
        r['lote'] = r.pop('n'); r['leilao'] = leilao
        r['veiculo'] = fipe_est.tipo_veiculo(r['titulo'])
        r['origem'] = r.get('origem') or 'sem'
        if r.get('fipe') and r.get('modelo_fipe'): r['fipe_confere'] = fipe_est.modelo_confere(r['titulo'], r['modelo_fipe'])
        out.append(r)
    return out
