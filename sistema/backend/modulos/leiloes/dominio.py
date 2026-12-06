"""Regras puras da análise grátis (sem IA): qual versão da FIPE é a do lote e até quanto dar de lance.
Vieram do painel atual (dominio/versao.py, dominio/veiculo.py, dados/bt_fipe.py e analise.faixa_fipe),
com duas correções:
- o leiloeiro CORTA palavras para caber no título ("PLATINU" = Platinum, "COMFORTL" = Comfortline):
  palavra do título com 4+ letras casa com a palavra da FIPE que começa igual;
- modelo colado no motor ("CRETA1TF" = Creta 1.0 TF) é separado antes de comparar.
Sem Django, sem rede."""

import re
import unicodedata
from dataclasses import dataclass

COMISSAO = 0.05
TAXA_PADRAO = 1500.0

# abreviações de título e de nome FIPE (as mesmas do painel)
ABBR = [
    (r'\b10TAT?\b', ' 1.0 TB AUT '),
    (r'\b10TMT\b', ' 1.0 TB MEC '),
    (r'\b10MT\b', ' 1.0 MEC '),
    (r'\b1\.0MT\b', ' 1.0 MEC '),
    (r'\b10M\b', ' 1.0 MEC '),
    (r'\b1\.0M\b', ' 1.0 MEC '),
    (r'\b16A\b', ' 1.6 AUT '),
    (r'\b1\.6A\b', ' 1.6 AUT '),
    (r'\b18A\b', ' 1.8 AUT '),
    (r'\b16\b', ' 1.6 '),
    (r'\b14\b', ' 1.4 '),
    (r'\b18\b', ' 1.8 '),
    (r'\b20\b', ' 2.0 '),
    (r'\b10\b', ' 1.0 '),
    (r'\b15\b', ' 1.5 '),
    (r'\b13\b', ' 1.3 '),
    (r'\bAT\d?\b', ' AUT '),
    (r'\bMT\b', ' MEC '),
    (r'\bJOYE\b', ' JOY '),
    (r'\bLT[12]\b', ' LT '),
    (r'\bSEDITION\b', ' S EDITION '),
    (r'\bEXPR\b', ' EXPRESSION '),
    (r'\bAUTH\b', ' AUTHENTIQUE '),
    (r'\bLONG\b', ' LONGITUDE '),
    (r'\bTF\b', ' TB FLEX '),
    (r'\b1TF\b', ' 1.0 TB FLEX '),
    (r'\bCL\b', ' COMFORTLINE '),
    (r'\bHL\b', ' HIGHLINE '),
    (r'\bAD\b', ' AUT '),
    (r'\bINTENS\b', ' INTENSE '),
    (r'\bCOMFOR\b', ' COMFORT '),
    (r'\bCVT\b', ' AUT '),
    (r'\bSD\b', ' SEDAN '),
    (r'\bHA\b', ' '),
    (r'C4CACTUS', 'C4 CACTUS'),
    (r'HB20S', ' HB20S '),
    (r'\bTIT2AT\b', ' TITANIUM AUT '),
    (r'\bMPI\b', ' 1.0 '),
    (r'\bTCROSS\b', ' T-CROSS '),
    (r'\b(\d)(\d)A\b', r' \1.\2 AUT '),
    (r'\b(\d)(\d)(VVT|SCE|TSI|MPI)\b', r' \1.\2 '),
    (r'\bUX250H\b', ' UX 250H '),
]
SIGLAS_TITULO = [
    (r'\bT CROSS\b', 'TCROSS'),
    (r'\bWK\b', 'WEEKEND'),
    (r'\bAE\b', 'AUT'),
    (r'\bA/T\b', 'AUT'),
    (r'\bTA\b', 'AUT'),
    (r'\bAUTOMATIC[OA]\b', 'AUT'),
    (r'\bMANUAL\b', 'MEC'),
    (r'\bHIB(RIDO)?\b', 'HIBRIDO'),
    (r'\bTL\b', 'TRENDLINE'),
    (r'\bMB5\b', ' '),
    (r'\bAF5\b', ' '),
    (r'\bD\s*$', ' DIESEL '),
    (r'\bA\s*$', ' AUT '),
]  # 'COMPASS TRAILHAWK D' = diesel
SIGLAS_FIPE = {
    'HIG': 'HIGHLINE',
    'HIGH': 'HIGHLINE',
    'COMFOR': 'COMFORTLINE',
    'COMF': 'COMFORTLINE',
    'COMFORT': 'COMFORTLINE',
    'TREND': 'TRENDLINE',
    'DIES': 'DIESEL',
    'HIB': 'HIBRIDO',
    'HYBRID': 'HIBRIDO',
    'ELET': 'ELETRICO',
    'EV': 'ELETRICO',
    'LIM': 'LIMITED',
    'LTD': 'LIMITED',
    'LONGIT': 'LONGITUDE',
    'TB': 'TURBO',
    'PLAT': 'PLATINUM',
    'HAT': 'HATCH',
    'SED': 'SEDAN',
    'SD': 'SEDAN',
    'ADV': 'ADVENTURE',
    'WEEK': 'WEEKEND',
    'TURB': 'TURBO',
}
GENERICOS = {
    'FLEX',
    'TURBO',
    'TB',
    'AUT',
    'MEC',
    '16V',
    '8V',
    '12V',
    '4P',
    '5P',
    '2P',
    'GASOLINA',
    'ALCOOL',
    'MPI',
    'TSI',
    'T',
    'MSI',
    'TURB',
}
COMBUSTIVEIS = ('DIESEL', 'HIBRIDO', 'ELETRICO')
NAO_NOME = ('NOVO', 'NOVA', 'NEW', 'GRAND')


def norm(s: str) -> str:
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()


def descolar(t: str) -> str:
    """'CRETA1TF' -> 'CRETA 1TF' · 'ONIX10MT' -> 'ONIX 10MT' (modelo grudado no motor)."""
    t = re.sub(r'\b([A-Z]{3,})(\d[\dA-Z.]*)\b', r'\1 \2', t)
    t = re.sub(r'\b(HB20[SX]?)(\d)', r'\1 \2', t)  # 'HB20S10TA' -> 'HB20S 10TA'
    # cabine colada na versão e tração colada na cabine: 'XLSCD4' -> 'XLS CD 4X4' · 'CD4X4' -> 'CD 4X4'
    t = re.sub(r'\b(XLS|XLT|XL|SRV|SR|LTZ|LT|LS|LIMITED)(CD|CS)', r'\1 \2', t)
    t = re.sub(r'\b(CD|CS)(4X4|4X2)\b', r'\1 \2', t)
    t = re.sub(r'\b(CD|CS) ?4\b', r'\1 4X4', t)
    t = re.sub(r'\b(CD|CS) ?2\b', r'\1 4X2', t)
    # câmbio + motor do código do Detran: '4A22C' / 'A22C' = automático 2.2 · 'M22C' = manual 2.2
    t = re.sub(r'\b4([AM]\d\dC?)\b', r' 4X4 \1 ', t)  # 'CD4A22C' -> o 4 é a tração
    t = re.sub(r'\bA(\d)(\d)C?\b', r' AUT \1.\2 ', t)
    t = re.sub(r'\bM(\d)(\d)C?\b', r' MEC \1.\2 ', t)
    return t


def tokens(s: str) -> list[str]:
    s = ' ' + descolar(norm(s)) + ' '
    for a, b in ABBR:
        s = re.sub(a, b, s)
    return [t for t in re.split(r'[\s/]+', s) if t]


def modelo_do_titulo(titulo: str) -> str:
    """'I/FORD FUSION TITGTDIFWD' -> 'FUSION TITGTDIFWD' · 'HYUNDAI/CRETA1TF PLATINU' -> 'CRETA1TF PLATINU'."""
    t = re.sub(r'^(I|IMP)/', '', norm(titulo)).strip()
    cab = t.split(' ', 1)[0]
    if '/' in cab:
        return t.split('/', 1)[1]
    return t.split(' ', 1)[1] if ' ' in t else t


def ano_modelo(ano) -> int | None:
    try:
        return int(str(ano).split('/')[-1])
    except (TypeError, ValueError):
        return None


def cilindradas(txt: str) -> set[str]:
    return set(re.findall(r'(?<![\d.])([1-6]\.\d)(?![\d])', ' '.join(tokens(txt))))


def _casa(a: str, b: str) -> bool:
    """palavra do título `a` casa com a da FIPE `b`: igual, ou `a` cortada (4+ letras) do começo de `b`."""
    return a == b or (len(a) >= 3 and a.isalpha() and b.startswith(a)) or (len(b) >= 4 and a.startswith(b))


def modelo_confere(titulo: str, modelo_fipe: str) -> bool:
    """o nome do modelo do título aparece no da FIPE (evita FOX -> Gol) e, se os dois dizem o motor, é o mesmo."""
    if not modelo_fipe:
        return False
    tok = [
        x
        for x in re.split(r'[^A-Z0-9]+', descolar(modelo_do_titulo(titulo)))
        if len(x) >= 2 and x not in NAO_NOME
    ]
    if tok:
        alvo = re.split(r'[^A-Z0-9]+', norm(modelo_fipe))
        junto = re.sub(r'[^A-Z0-9]', '', norm(modelo_fipe))
        if not (any(_casa(tok[0], a) for a in alvo) or (len(tok[0]) >= 3 and tok[0] in junto)):
            return False
        if any(
            a != tok[0]
            and (
                re.fullmatch(re.escape(tok[0]) + r'[SX]', a)
                or (a and re.fullmatch(re.escape(a) + r'[SX]', tok[0]))
            )
            for a in alvo[:1]
        ):
            return False  # HB20 não é HB20S nem HB20X (outro carro)
    ct, cf = cilindradas(modelo_do_titulo(titulo)), cilindradas(modelo_fipe)
    if ct and cf and not (ct & cf):
        return False
    # moto: 'YBR150' não é 'YBR 125i'
    mt, mf = _cc(descolar(modelo_do_titulo(titulo))), _cc(norm(modelo_fipe))
    return not (mt and mf and not (mt & mf))


def _cc(txt: str) -> set[str]:
    return set(re.findall(r'(?<![\d.])([1-9]\d{2})(?:I|CC)?\b', txt))


def _norm_fipe(txt: str) -> list[str]:
    return [SIGLAS_FIPE.get(t.strip('.()'), t.strip('.()')) for t in tokens(txt) if t.strip('.()')]


def tokens_titulo(titulo: str) -> list[str]:
    t = ' ' + descolar(modelo_do_titulo(titulo)) + ' '
    for a, b in SIGLAS_TITULO:
        t = re.sub(a, b, t)
    return _norm_fipe(t)


def dicas(titulo: str, dica: str = '') -> dict:
    """o que dá para saber sem a versão (título + ficha do lote): combustível, câmbio, 4x4."""
    tk = set(tokens_titulo(titulo))
    d = ' ' + norm(dica) + ' '
    comb = next((c for c in COMBUSTIVEIS if c in tk), None)
    if not comb:
        if re.search(r'COMBUSTIVEL:\s*DIESEL|\bDIESEL\b', d):
            comb = 'DIESEL'
        elif re.search(r'HIBRIDO', d):
            comb = 'HIBRIDO'
        elif re.search(r'COMBUSTIVEL:\s*ELETRIC', d):
            comb = 'ELETRICO'
        elif re.search(r'COMBUSTIVEL:\s*FLEX|GASOL/ALC|ALC/GASOL', d):
            comb = 'FLEX'
        elif re.search(r'COMBUSTIVEL:\s*GASOLINA', d):
            comb = 'GASOLINA'
    cambio = (
        'AUT'
        if 'AUT' in tk or re.search(r'CAMBIO:\s*AUTOM', d)
        else ('MEC' if 'MEC' in tk or re.search(r'CAMBIO:\s*MANUAL', d) else None)
    )
    return {'combustivel': comb, 'cambio': cambio, 'x4': '4X4' in tk or bool(re.search(r'\b4X4\b', d))}


def _pode(op: list[str], h: dict) -> bool:
    s = set(op)
    c = h['combustivel']
    if c in COMBUSTIVEIS and c not in s:
        return False
    if c in ('FLEX', 'GASOLINA') and s & set(COMBUSTIVEIS):
        return False
    # sem dica de combustível o diesel fica: na dúvida a escolha já é a mais barata, e há versões
    # que só existem a diesel (Compass Trailhawk, Ranger 2.2)
    if h['cambio'] == 'AUT' and 'MEC' in s:
        return False
    if h['cambio'] == 'MEC' and 'AUT' in s:
        return False
    return not (h['x4'] and not ({'4X4', 'AWD', '4WD'} & s))


@dataclass(frozen=True)
class Versao:
    modelo: str
    valor: float
    codigo: str
    incerta: bool
    faixa: tuple[float, float] | None
    n: int
    motivo: str


def escolher(titulo: str, opcoes: list[dict], dica: str = '') -> Versao | None:
    """opcoes = [{'modelo','valor','codigo'}] da FIPE (mesma marca/ano). Escolhe a versão do título;
    se não der para saber, a MAIS BARATA das possíveis, marcada como incerta (nunca um limite alto por chute)."""
    ops = [o for o in opcoes if o.get('valor') and modelo_confere(titulo, o['modelo'])]
    if not ops:
        return None
    h = dicas(titulo, dica)
    tk = tokens_titulo(titulo)
    nome = tk[0] if tk else ''
    extras = [t for t in tk[1:] if t not in GENERICOS and not re.fullmatch(r'[\d.]+', t) and t != nome]
    boas = [o for o in ops if _pode(_norm_fipe(o['modelo']), h)] or ops
    if h['combustivel'] == 'FLEX':
        boas = [o for o in boas if 'FLEX' in _norm_fipe(o['modelo'])] or boas
    if 'TURBO' not in tk:  # o título não fala em turbo ('HB20 1.0M'): fica a versão aspirada, se houver
        boas = [o for o in boas if 'TURBO' not in _norm_fipe(o['modelo'])] or boas

    def pontos(o: dict) -> int:
        lt = _norm_fipe(o['modelo'])
        return sum(1 for t in extras if any(_casa(t, x) for x in lt))

    melhor = max(pontos(o) for o in boas)
    if extras and melhor > 0:
        topo = [o for o in boas if pontos(o) == melhor]
        if len(topo) > 1 and melhor == len(extras):
            # empate com o título todo entendido: fica a versão com menos palavras que o título NÃO diz ('Corolla XEi', não 'Corolla Fielder SW XEi')
            menos = min(_sobra(o, tk) for o in topo)
            topo = [o for o in topo if _sobra(o, tk) == menos]
        if len(topo) == 1:
            o = topo[0]
            return Versao(o['modelo'], o['valor'], o.get('codigo', ''), False, None, 1, 'versão do título')
        boas = topo
    o = min(boas, key=lambda x: x['valor'])
    vs = [x['valor'] for x in boas]
    if len(boas) == 1:
        return Versao(o['modelo'], o['valor'], o.get('codigo', ''), False, None, 1, 'única versão possível')
    return Versao(
        o['modelo'],
        o['valor'],
        o.get('codigo', ''),
        True,
        (min(vs), max(vs)),
        len(boas),
        'o título não diz a versão',
    )


_NEUTRAS = (
    GENERICOS
    | set(COMBUSTIVEIS)
    | {'4X4', '4X2', 'AWD', '4WD', 'TDI', 'TD', 'D4-D', 'SEDAN', 'SED', 'HATCH', 'V6', 'V8'}
)


def _sobra(o: dict, tk: list[str]) -> int:
    """palavras do NOME da versão (antes do motor '1.8') que o título não diz."""
    nome = []
    for x in _norm_fipe(o['modelo']):
        if re.fullmatch(r'[1-9]\.\d', x):
            break
        nome.append(x)
    return sum(
        1
        for x in nome[1:]
        if x not in _NEUTRAS
        and not re.fullmatch(r'[\d.]+[A-Z]*|\d+CV', x)
        and not any(_casa(t, x) for t in tk)
    )


def aviso(v: Versao | None) -> str:
    if not v or not v.incerta:
        return ''
    a, b = v.faixa
    return (
        f'Versão incerta: o título não diz qual é. Usei a mais barata de {v.n} possíveis '
        f'(FIPE de R$ {a:,.0f} a R$ {b:,.0f}).'
    ).replace(',', '.')


def faixa_fipe(fipe: float, sinistro: bool, taxa: float) -> dict:
    """Até quanto dar de LANCE só pela FIPE: desconto 20% (35% se sinistro/sucata), menos a taxa, sem a
    comissão de 5%. Ótimo = 70% do máximo, bom = 85%. Mesma regra do painel."""
    desc = 0.35 if sinistro else 0.20
    mx = max(0.0, (fipe * (1 - desc) - taxa) / (1 + COMISSAO))
    return {'maximo': round(mx), 'bom': round(mx * 0.85), 'otimo': round(mx * 0.70), 'desconto': desc}


def pode_atualizar_lances(link_site: str, leiloeiro: str, codigo: str = '') -> bool:
    """dá para ler os lances de novo no site? Basta o link OU o código do leilão (o que veio do painel
    atual não tem link). A Sodré bloqueia leitura por robô e NÃO contornamos: lá o lance chega pelo telão."""
    return bool(link_site or codigo) and leiloeiro != 'sodre'
