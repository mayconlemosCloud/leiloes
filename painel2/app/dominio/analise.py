"""ANÁLISE DE CADA LOTE — mesmas colunas e mesmas contas da planilha leiloes_por_leiloeiro_v8.xlsx (aba Freitas + Premissas).
Regra pura (sem banco, sem rede). Os LANCES nunca são digitados: saem da regra
  desconto total  = desconto do perfil + ajuste dos chineses   (ou o "desconto_total" escrito à mão)
  valor de leilão = FIPE × (1 − desconto total)                (sem FIPE: mediana da OLX)
  lance máximo    = (valor de leilão − taxa − outros custos) / (1,05 + logística)
  logística       = % do lance que algumas seguradoras cobram junto no boleto (ex.: Yelum 2,5/3/5%); vazio = 0
  lance bom = 70% do máximo · lance médio = 85% · apertado até 100% · acima = passou
  Frete, transferência e reparo NUNCA entram.
"""
import re

PREMISSAS = {   # aba "Premissas" da planilha
    'perfis': {'Desconto – Carro limpo': 0.20, 'Desconto – Defeito mecânico/elétrico': 0.30,
               'Desconto – Sinistro recuperado ou blindado': 0.35, 'Desconto – Defeito grave ou estrutural': 0.40},
    'comissao': 0.05, 'outros_custos': 0.0, 'fase_bom': 0.70, 'fase_medio': 0.85,
    'chines': {'Alta': 0.05, 'Média': 0.02, 'Baixa': 0.0}, 'chines_caindo': 0.03,
    'taxa_padrao': 2350.0, 'min_anuncios_olx': 10,
}
PERFIL_PADRAO = 'Desconto – Carro limpo'
PERFIS = list(PREMISSAS['perfis'])
COMISSAO = PREMISSAS['comissao']
TAXA_PADRAO = PREMISSAS['taxa_padrao']

def log_pct(v):
    """logística escrita em % (2,5 -> 0,025). Vazio = 0."""
    try: return max(0.0, float(v)) / 100 if v not in (None, '') else 0.0
    except (TypeError, ValueError): return 0.0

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
    'logistica':         ('Logística (% do lance)', 'numero', '% do lance cobrado junto no boleto (ex.: 2,5, 3 ou 5); vazio = 0'),
    'perfil_desconto':   ('Perfil de desconto', 'texto', 'um de: ' + ' | '.join(PREMISSAS['perfis'])),
    'exposicao_chineses':('Exposição aos chineses', 'texto', 'Alta, Média ou Baixa'),
    'ja_caindo':         ('Já está caindo?', 'texto', 'Sim se FIPE caiu 5%+ em 6 meses, 0 km caiu 4%+ ou usado vale 88%+ do 0 km'),
    'chineses_texto':    ('Carros chineses e mercado', 'texto', 'explicação curta'),
    'desconto_total':    ('Desconto total do carro (%) – pode editar', 'numero', 'deixe vazio: o banco calcula perfil + chineses'),
}
CALCULADOS = ['ajuste_chines', 'desconto_aplicado', 'valor_leilao', 'olx_menos_desconto', 'lance_maximo', 'lance_bom', 'lance_medio']
ORIGENS = ('planilha', 'ia', 'auto', 'manual', 'fipe', 'sem')   # quem preencheu a linha

class Invalido(ValueError): pass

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
        mx = max(0.0, (d['valor_leilao'] - taxa - outros) / (1 + p['comissao']))     # logística NÃO entra no lance: só no total a pagar
        d.update(lance_maximo=round(mx), lance_bom=round(mx * p['fase_bom']), lance_medio=round(mx * p['fase_medio']))
    else:
        d.update(valor_leilao=None, lance_maximo=None, lance_bom=None, lance_medio=None)
    d['olx_menos_desconto'] = round(d['olx_mediana'] * (1 - d['desconto_aplicado'])) if d.get('olx_mediana') else None
    return d

def faixa_fipe(fipe, status='', taxa=TAXA_PADRAO, desconto=None):
    """estimativa só pela FIPE (lote sem ficha lida): limpo 20%, sinistro/sucata 35%."""
    sinistro = 'SINISTRO' in (status or '').upper() or 'SUCATA' in (status or '').upper()
    desc = desconto if desconto is not None else (0.35 if sinistro else 0.20)
    mx = max(0, (fipe * (1 - desc) - taxa) / (1 + COMISSAO))
    return dict(fipe=fipe, taxa=taxa, desconto=desc, bom=round(mx * 0.70), medio=round(mx * 0.85), maximo=round(mx), sinistro=sinistro)

def total_se_ganhar(lance, taxa=None, logistica=None):
    """o que se paga ao ganhar: lance + comissão 5% + logística (% do lance, se houver) + taxa do lote (NUNCA frete/transferência/reparo)."""
    return lance * (1 + COMISSAO + log_pct(logistica)) + (TAXA_PADRAO if taxa is None else taxa)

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

def limpar(dados, tolerante=False):
    """valida os campos. tolerante=True (IA/importação): nada trava — o que não der para ler fica vazio e vira aviso.
    -> (campos limpos, avisos)."""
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

def mesclar(atual, novo, ano_site=None):
    """linha atual + campos novos -> linha completa já calculada (campos não enviados ficam como estavam)."""
    d = {k: (atual or {}).get(k) for k in CAMPOS}
    d.update(novo)
    d['ano'] = d.get('ano') or ano_site
    return calcular(d)

# chaves antigas (faixas.json / estudo.json / estimativa / planilha modelo) -> colunas da planilha
_DE_PARA = {'nome': 'carro', 'olx': 'olx_mediana', 'olx_ex': 'olx_exemplo', 'defeito': 'defeitos', 'perfil': 'perfil_desconto',
            'chines': 'chineses_texto', 'exposicao': 'exposicao_chineses', 'caindo': 'ja_caindo', 'desconto': 'desconto_total'}

def de_chaves_antigas(dados, veiculo='carro'):
    d = {}
    for k, v in (dados or {}).items():
        k2 = _DE_PARA.get(k, k)
        if k2 in CAMPOS and (k2 not in d or k == k2): d[k2] = v
    if 'tipo' not in d and veiculo in ('moto', 'caminhao'): d['tipo'] = 'Moto' if veiculo == 'moto' else 'Caminhão'
    return d

def faixa(r):
    """linha da análise -> o que o painel desenha."""
    if not r: return None
    f = dict(nome=r['carro'], tipo=r['tipo'], km=r['km'], nota=r['nota'], opiniao=r['opiniao'], fipe=r['fipe'], modelo_fipe=r['modelo_fipe'],
             olx=r['olx_mediana'], olx_n=r['olx_n'], olx_ex=r['olx_exemplo'], olx_link=r['olx_link'], revenda=r['revenda'],
             defeitos=r['defeitos'], documento=r['documento'], patio=r['patio'], taxa=r['taxa'] or TAXA_PADRAO, taxa_lida=r['taxa'] is not None,
             logistica=log_pct(r.get('logistica')) or None,
             desconto=r['desconto_aplicado'], perfil=r['perfil_desconto'], chines=r['chineses_texto'], exposicao=r['exposicao_chineses'],
             caindo=r['ja_caindo'], gravidade=r['gravidade'], bom=r['lance_bom'], medio=r['lance_medio'], maximo=r['lance_maximo'],
             estimada=r['origem'] == 'fipe', origem=r['origem'])
    return {k: v for k, v in f.items() if v is not None}

def alertas(r):
    """o que merece uma olhada antes de dar lance (linha da análise + dados do site)."""
    a = []
    if r.get('aviso'): a.append(r['aviso'])
    if r.get('origem') == 'sem': return a
    if r.get('fipe_confere') is False: a.append('versão FIPE não confere com o título do site')
    if not r.get('fipe'): a.append('sem FIPE: não há lance calculado')
    if r.get('taxa') is None: a.append('taxa não lida da ficha (usando R$ 2.350)')
    if r.get('nota') is None and r.get('origem') != 'fipe': a.append('sem nota')
    if re.search(r'grave|estrutural', r.get('gravidade') or '', re.I) and re.search('limpo', r.get('perfil_desconto') or '', re.I):
        a.append('defeito grave mas perfil "carro limpo"')
    if re.search(r'sinistro|sucata', f"{r.get('status') or ''} {r.get('documento') or ''}", re.I) and re.search('limpo', r.get('perfil_desconto') or '', re.I):
        a.append('sinistro/sucata com perfil "carro limpo"')
    if r.get('lance_maximo') and r.get('fipe') and r['lance_maximo'] / r['fipe'] > 0.75: a.append('máximo acima de 75% da FIPE')
    if r.get('origem') == 'fipe':
        lida = r.get('defeitos') and not str(r['defeitos']).lower().startswith('estimativa')
        a.append('estimativa pela FIPE com a ficha do site: clique Analisar para nota e opinião' if lida else 'só estimativa: ninguém leu a ficha')
    return a
