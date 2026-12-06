"""O que está escrito NA TELA do vídeo do leilão (regras puras sobre o texto do OCR). Veio do painel
atual, onde já funciona na Freitas. Tela da Freitas (854x480): faixa de cima com "Lote / Lance Atual",
caixa da fase ("DOU-LHE UMA"), caixa do último lance e a linha com o nome do carro."""

import difflib
import re

REGIOES = {
    'topo': (40, 58, 770, 95),
    'fase': (650, 105, 810, 138),
    'caixa': (575, 145, 810, 200),
    'titulo': (45, 395, 810, 418),
}
TAMANHO = (854, 480)
FASES = (
    'DOU-LHE UMA',
    'DOU-LHE DUAS',
    'HOMOLOGANDO',
    'VENDIDO',
    'CONDICIONAL',
    'SEM LICITANTE',
    'REPASSE',
    'RETIRADO',
    'EM PREG',
)


def valor(txt: str | None, primeiro: bool = False) -> float | None:
    m = re.findall(r'R\s?[$S5]\s?([\d.]+,\d\d)', txt or '')  # o OCR às vezes lê "R$" como "RS"
    if not m:
        return None
    return float((m[0] if primeiro else m[-1]).replace('.', '').replace(',', '.'))


def normaliza_fase(f: str | None) -> str:
    f = re.sub(r'\s+', ' ', f or '').strip().upper()
    f = re.sub(r'DOU\s*-?\s*LHE\s*', 'DOU-LHE ', f)
    for chave in FASES:
        if chave in f:
            return 'EM PREGÃO' if chave == 'EM PREG' else chave
    return ''


def interpretar(t: dict[str, str]) -> dict:
    """textos das regiões -> {'lote','lance','fase','titulo'}. Lance 0 ou "lance inicial" = sem lance."""
    topo = t.get('topo', '')
    m = re.search(r'lote\D{0,6}(\d{3})', topo, re.I) or re.match(r'\D{0,8}(\d{3})\b', topo)
    caixa = t.get('caixa') or ''
    if re.search(r'inicial', caixa, re.I):
        lance = None
    else:
        # Sem a caixa, vale o "Lance Atual" da faixa de cima: é o PRIMEIRO valor dela. Os outros são
        # incremento, despesas e logística (R$ 350 virava lance quando a leitura pegava o último).
        atual = re.search(r'Lance\s*Atual\W*(R\s?[$S5]\s?[\d.]+,\d\d)', topo, re.I)
        lance = (
            valor(caixa)
            or valor(atual.group(1) if atual else re.split(r'Incr', topo)[0], primeiro=True)
            or None
        )
    return {
        'lote': int(m.group(1)) if m else None,
        'lance': lance,
        'fase': normaliza_fase(t.get('fase')),
        'titulo': (t.get('titulo') or '').strip(),
    }


def _limpa(s: str | None) -> str:
    s = (s or '').upper().split(',')[0]
    return re.sub(r'[^A-Z0-9]', '', s.replace('O', '0').replace('I', '1'))


def lote_pelo_titulo(titulo: str, titulos: dict[int, str]) -> int | None:
    """carro escrito na tela -> nº do lote (só se o nome bater bem com UM lote)."""
    alvo = _limpa(titulo)
    if len(alvo) < 6:
        return None
    notas = sorted(
        ((difflib.SequenceMatcher(None, alvo, _limpa(t)).ratio(), n) for n, t in titulos.items()),
        reverse=True,
    )
    if notas and notas[0][0] >= 0.8 and (len(notas) == 1 or notas[0][0] - notas[1][0] >= 0.06):
        return notas[0][1]
    return None


def conferir(res: dict, titulos: dict[int, str]) -> dict:
    """O número lido precisa existir no leilão; sem número, tenta pelo nome do carro. Nunca chuta."""
    if titulos and res.get('lote') not in titulos:
        res['lote'] = lote_pelo_titulo(res.get('titulo', ''), titulos)
    return res
