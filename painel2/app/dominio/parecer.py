"""PARECER DETALHADO de um lote (regra pura, grátis, sem IA e sem rede).
Explica em palavras simples o que a análise já tem: cada defeito declarado (o que é, risco, ideia de custo),
a monta, o documento, o mercado (FIPE x OLX), a conta e o que olhar na visita.
Os custos de conserto/documento são só uma IDEIA para decidir — nunca entram no lance (regra fixa)."""
import re
from .analise import COMISSAO, TAXA_PADRAO, log_pct

# (regex na ficha, o que é, risco: baixo|medio|alto, ideia de custo)
DEFEITOS = [
    (r'MOTOR E C[AÂ]MBIO DANIFICAD|MOTOR E CAMBIO DANIFICAD', 'motor e câmbio danificados: o leiloeiro não diz o que é; pode ser pouco ou o conjunto todo',
     'alto', 'motor R$ 5 a 20 mil + câmbio R$ 3 a 15 mil'),
    (r'MOTOR DESMONTADO|DEPENAD|PE[ÇC]AS DO MOTOR|MOTOR FALTANDO|SEM MOTOR', 'motor desmontado ou faltando peças: quase sempre motor completo',
     'alto', 'R$ 10 a 30 mil (motor usado/retífica)'),
    (r'MOTOR:?\s*DANIFICADO|MOTOR DANIFICADO|MOTOR DANFICADO', 'motor danificado: o leiloeiro não diz o que é; vai de um sensor até motor fundido',
     'alto', 'R$ 5 a 20 mil (retífica); turbo, híbrido ou importado custam mais'),
    (r'BIELA|CABE[ÇC]OTE|[ÁA]GUA NO C[ÁA]RTER|MISTURANDO|VALVULAS|QUEIMANDO', 'defeito interno de motor declarado', 'alto', 'R$ 6 a 20 mil'),
    (r'C[AÂ]MBIO:?\s*DANIFICAD|CAMBIO DANIFICAD', 'câmbio danificado', 'alto', 'manual R$ 2 a 5 mil · automático/CVT R$ 6 a 15 mil'),
    (r'INC[ÊE]NDIO', 'veículo de incêndio: fiação, plásticos e vidros costumam estar perdidos; muitas vezes não compensa', 'alto', 'difícil de prever; pode passar do valor do carro'),
    (r'ALAGAMENTO|ENCHENTE', 'pegou água (alagamento): elétrica e motor podem dar defeito por meses', 'alto', 'difícil de prever'),
    (r'LONGARINA|DANOS? ESTRUTURA|MONOBLOCO', 'dano estrutural (longarina/monobloco): mexe na segurança e derruba a revenda', 'alto', 'R$ 3 a 15 mil em funilaria'),
    (r'AIR.?BAGS?:?\s*DANIFICAD|AIR.?BAG|AIRBAG', 'airbags avariados ou acionados: indica batida forte', 'medio', 'R$ 3 a 10 mil para repor'),
    (r'AVARIADO POR BAIXO|COLIS[ÃA]O POR BAIXO', 'batida por baixo: pode ter cárter, suspensão, agregado ou assoalho', 'medio', 'R$ 1 a 6 mil'),
    (r'ARREFECIMENTO', 'sistema de arrefecimento danificado (radiador/ventoinha): se esquentou, o motor pode ter sofrido', 'medio', 'R$ 800 a 3 mil'),
    (r'CORREIA', 'correia danificada: não dar partida antes de trocar (pode empenar válvulas)', 'medio', 'R$ 500 a 2 mil (sem válvulas)'),
    (r'INJE[ÇC][ÃA]O', 'injeção eletrônica danificada', 'medio', 'R$ 1 a 4 mil'),
    (r'EL[ÉE]TRICA', 'parte elétrica com defeito', 'medio', 'R$ 500 a 4 mil'),
    (r'FERRUGEM|ENFERRUJADO', 'ferrugem: se pegar o chassi, pode exigir remarcação', 'medio', 'difícil de prever'),
    (r'MOTOR INSTALADO N[ÃA]O PERTENCE|MOTOR N[ÃA]O ORIGINAL', 'motor diferente do documento: precisa regularizar no Detran (nota do motor + vistoria); pode não ser aceito',
     'medio', 'R$ 1 a 3 mil de documentação'),
    (r'COLIS[ÃA]O(?! POR BAIXO)', 'batida (colisão): a monta abaixo diz o tamanho do estrago; veja nas fotos/visita', 'baixo', 'depende da batida'),
    (r'SEM CHAVE', 'sem chave: precisa fazer chave codificada', 'baixo', 'R$ 500 a 1.500 (carros de luxo até R$ 3 mil)'),
    (r'GNV|KIT G', 'kit GNV sem certificado do Inmetro: regularizar (inspeção + documento) ou retirar o kit', 'baixo', 'R$ 600 a 1.500'),
    (r'COR DO VE[IÍ]CULO DIVER', 'cor diferente do documento: alterar no Detran com vistoria', 'baixo', 'R$ 300 a 800'),
    (r'GRAVA[ÇC][ÃA]O DO NUMERO DO CHASSI|GRAVA[ÇC][ÃA]O DO N', 'sem gravação do chassi nos vidros: regravar para a vistoria', 'baixo', 'R$ 150 a 400'),
    (r'COMANDO DUPLO', 'consta comando duplo de pedais (carro de autoescola): embreagem e câmbio costumam ter uso pesado', 'baixo', 'ajuste do documento R$ 300 a 800'),
    (r'PARA.?BRISA', 'para-brisa danificado', 'baixo', 'R$ 500 a 2 mil'),
    (r'ESTEPE', 'sem estepe', 'baixo', 'R$ 300 a 800'),
]
MONTA = {
    'PEQUENA': ('Pequena monta', 'baixo', 'dano leve: o carro volta a rodar só com o conserto, sem vistoria especial.'),
    'MÉDIA': ('Média monta', 'medio', 'dano médio: depois do conserto precisa de vistoria com CSV (Inmetro) para rodar; '
              'o registro fica no histórico e alguns seguros recusam ou cobram mais. Revenda menor.'),
    'GRANDE': ('Grande monta', 'alto', 'GRANDE MONTA: em geral só vale como peças; não volta a circular.'),
}
RISCO_TXT = {'baixo': 'risco baixo', 'medio': 'risco médio', 'alto': 'risco alto'}


def _txt(*v):
    return ' '.join(str(x) for x in v if x).upper()

def _r(v):
    return '—' if v is None else 'R$ ' + f'{round(v):,}'.replace(',', '.')

def defeitos(texto):
    """-> [{'txt','risco','custo'}] na ordem de gravidade (cada defeito uma vez)."""
    u = _txt(texto); out, vistos = [], set()
    for rx, txt, risco, custo in DEFEITOS:
        if re.search(rx, u) and txt not in vistos:
            # 'motor e câmbio' já cobre 'motor danificado' e 'câmbio danificado' sozinhos
            if 'motor e câmbio' in ' '.join(x['txt'] for x in out) and (txt.startswith('motor danificado') or txt.startswith('câmbio')): continue
            if txt.startswith('motor danificado') and any(x['txt'].startswith('motor desmontado') for x in out): continue
            vistos.add(txt); out.append(dict(txt=txt, risco=risco, custo=custo))
    return out

def monta(texto):
    u = _txt(texto)
    for k, v in MONTA.items():
        if re.search(k + r'\s+MONTA', u) or (k == 'MÉDIA' and 'MEDIA MONTA' in u): return dict(txt=v[0], risco=v[1], explica=v[2])
    return None

def documento(texto, status=''):
    """pontos de documento (procedência, prazo, débitos, estado)."""
    u = _txt(texto, status); out = []
    if re.search(r'ROUBO|FURTO', u): out.append(dict(txt='roubo/furto recuperado: confira na visita se faltam peças (rodas, central, bancos, som)', risco='medio'))
    if 'SINISTRO' in u and 'RECUPERADO' in u: out.append(dict(txt='sinistro recuperado: consta no documento e reduz a revenda', risco='medio'))
    if re.search(r'RESTRI[ÇC][ÃA]O', u): out.append(dict(txt='tem restrição (administrativa/judicial): veja se o leiloeiro garante a baixa', risco='medio'))
    if re.search(r'REMARCA', u): out.append(dict(txt='chassi remarcado: revenda e seguro bem mais difíceis', risco='alto'))
    m = re.search(r'DOC ([A-Z]{2})\b', u)
    if m and m.group(1) != 'RJ': out.append(dict(txt=f'documento de {m.group(1)}: para rodar no RJ, transferência de outro estado (vistoria e placa; não entra na conta)', risco='baixo'))
    m = re.search(r'(\d+) DIAS [ÚU]TEIS', u)
    if m and int(m.group(1)) >= 30: out.append(dict(txt=f'documento sai em até {m.group(1)} dias úteis: o carro fica parado até lá', risco='baixo'))
    if re.search(r'D[ÉE]BITOS?|IPVA', u): out.append(dict(txt='IPVA/licenciamento atrasados ficam por sua conta: consulte os débitos pela placa antes', risco='medio'))
    return out

def _veredito(r, defs, mt):
    nota = r.get('nota')
    altos = [d for d in defs if d['risco'] == 'alto']
    bom, medio, mx = r.get('lance_bom'), r.get('lance_medio'), r.get('lance_maximo')
    if not mx:
        return dict(tom='atencao', titulo='Sem conta ainda', texto='Falta a FIPE (ou a versão certa): sem ela não dá para dizer até quanto ir.')
    if altos or (mt and mt['risco'] == 'alto') or (nota is not None and nota < 5):
        oque = altos[0]['txt'].split(':')[0] if altos else (mt['txt'].lower() if mt else 'nota baixa')
        return dict(tom='ruim', titulo='Arriscado',
                    texto=f'{oque[0].upper() + oque[1:]}. Só vale se sair até o lance ótimo ({_r(bom)}); acima disso o conserto come a vantagem. Visite antes.')
    if (nota is not None and nota >= 7.5) and not [d for d in defs if d['risco'] == 'medio'] and not (mt and mt['risco'] != 'baixo'):
        return dict(tom='bom', titulo='Boa oportunidade', texto=f'Defeitos leves. Pode disputar até o bom ({_r(medio)}); o máximo é {_r(mx)}.')
    return dict(tom='atencao', titulo='Vale disputar com cuidado',
                texto=f'Tem pontos a conferir (abaixo). Ideal até o ótimo ({_r(bom)}); no máximo o bom ({_r(medio)}).')

def _mercado(r):
    m = r.get('mercado') or {}
    c, l = m.get('comum') or {}, m.get('leilao') or {}
    fipe, out = r.get('fipe'), []
    if fipe: out.append(f'FIPE {_r(fipe)}' + (f' ({r["modelo_fipe"]})' if r.get('modelo_fipe') else ''))
    if c.get('mediana'):
        t = f'anúncios comuns no RJ: {_r(c["mediana"])} ({c.get("n")} anúncio(s))'
        if fipe:
            d = round((c['mediana'] / fipe - 1) * 100)
            t += f', {abs(d)}% {"acima" if d >= 0 else "abaixo"} da FIPE' + (' — mercado aquecido' if d >= 8 else ' — mercado fraco' if d <= -8 else '')
        out.append(t)
    if l.get('mediana'):
        out.append(f'carros de leilão anunciados: {_r(l["mediana"])} ({l.get("n")} anúncio(s))' + (f' — {round((1 - l["mediana"] / fipe) * 100)}% abaixo da FIPE' if fipe and l['mediana'] < fipe else ''))
    if not c.get('mediana') and not l.get('mediana'): out.append('preço da OLX ainda não buscado (botões "Buscar preço na OLX" abaixo)')
    if r.get('revenda'): out.append(f'revenda {r["revenda"].lower()}' + {'Alta': ': modelo que sai rápido', 'Baixa': ': demora a vender'}.get(r['revenda'], ''))
    if r.get('chineses_texto') and r['chineses_texto'] != 'não se aplica': out.append(r['chineses_texto'])
    return out

def _conta(r):
    mx, taxa = r.get('lance_maximo'), r.get('taxa') if r.get('taxa') is not None else TAXA_PADRAO
    if not mx: return []
    lg = log_pct(r.get('logistica'))
    tot = lambda v: v * (1 + COMISSAO + lg) + taxa
    out = [f'desconto usado: {round((r.get("desconto_aplicado") or 0) * 100)}% ({(r.get("perfil_desconto") or "").replace("Desconto – ", "").lower()}'
           + (f' + {round(r["ajuste_chines"] * 100)}% chineses' if r.get('ajuste_chines') else '') + ')']
    for rot, v in (('ótimo', r.get('lance_bom')), ('bom', r.get('lance_medio')), ('máximo', mx)):
        if v: out.append(f'lance {rot} {_r(v)} → você paga {_r(tot(v))} (lance + 5%' + (f' + logística {lg * 100:g}%' if lg else '') + f' + taxa {_r(taxa)})')
    l = ((r.get('mercado') or {}).get('leilao') or {}).get('mediana')
    if l:
        sobra = l - tot(mx)
        out.append(f'se pagar o máximo e vender como carro de leilão (~{_r(l)}): sobram {_r(sobra)} para conserto, documento e lucro'
                   if sobra > 0 else f'pagando o máximo, já fica acima do preço de carro de leilão anunciado ({_r(l)}): cuidado')
    return out

def _visita(r, defs, docs, texto):
    u = _txt(texto); out = []
    if any(d['risco'] == 'alto' and re.match(r'motor|defeito interno', d['txt']) for d in defs):
        out += ['ver se liga e se faz barulho (batida, fumaça azul ou branca)', 'puxar a vareta do óleo: óleo com "maionese" = água no motor']
    if any('câmbio' in d['txt'] for d in defs): out.append('ver se as marchas entram (automático: se engata D e R)')
    if any('batida por baixo' in d['txt'] or 'estrutural' in d['txt'] for d in defs): out.append('olhar por baixo: cárter, suspensão e longarinas')
    if any('roubo' in d['txt'] for d in docs): out.append('conferir o que falta: rodas, estepe, central multimídia, bancos, bateria')
    if 'HIBRIDO' in u or 'ELETRICO' in u or 'ELÉTRICO' in u: out.append('carro híbrido/elétrico: ver se o painel acusa falha da bateria de tração (troca é muito cara)')
    if any(d['txt'].startswith('motor diferente') for d in defs): out.append('pedir a nota/origem do motor trocado (sem ela o Detran não regulariza)')
    if any('GNV' in d['txt'] for d in defs): out.append('ver o estado do cilindro de GNV (validade) ou se vale retirar')
    out.append('fotografar os números do chassi e do motor e comparar com o documento')
    if any('IPVA' in d['txt'] for d in docs) or 'IPVA' in u: out.append('consultar débitos de IPVA/multas pela placa')
    return out

def parecer(r):
    """linha da análise (com 'mercado', 'titulo', 'status') -> parecer em seções para a ficha do lote."""
    texto = ' '.join(str(r.get(k) or '') for k in ('defeitos', 'documento', 'opiniao_ficha'))
    defs, mt, docs = defeitos(texto), monta(texto), documento(texto, r.get('status'))
    idade = []
    km = r.get('km')
    try: ano = int(str(r.get('ano') or r.get('ano_site') or '').split('/')[-1])
    except ValueError: ano = None
    if km: idade.append(f'{round(km):,} km'.replace(',', '.') + (f' (~{round(km / max(1, 2027 - ano)):,} km/ano)'.replace(',', '.') if ano else ''))
    else: idade.append('km não informado')
    if r.get('nota') is not None: idade.append(f'nota {r["nota"]:g} de 10')
    secoes = [
        dict(titulo='Defeitos declarados', itens=[dict(txt=d['txt'], risco=d['risco'], extra='ideia de custo: ' + d['custo']) for d in defs]
             + ([dict(txt=mt['txt'] + ': ' + mt['explica'], risco=mt['risco'])] if mt else [])
             or [dict(txt='nenhum defeito declarado na ficha (mas é vendido sem garantia nem teste)', risco='baixo')]),
        dict(titulo='Documento e procedência', itens=docs or [dict(txt='nada fora do normal escrito na ficha', risco='baixo')]),
        dict(titulo='Carro e mercado', itens=[dict(txt=x) for x in idade + _mercado(r)]),
        dict(titulo='A conta', itens=[dict(txt=x) for x in _conta(r)]),
        dict(titulo='Na visita, olhe', itens=[dict(txt=x) for x in _visita(r, defs, docs, texto)]),
    ]
    return dict(veredito=_veredito(r, defs, mt), secoes=[s for s in secoes if s['itens']],
                aviso='Os custos são só uma ideia para decidir — não entram no lance (a conta continua só lance + 5% + taxa).')
