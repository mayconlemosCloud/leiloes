"""Converte o jeito do leiloeiro falar valores em número (sem IA, só regras).
Ex.: "trinta e oito mil" -> 38000 · "36 e 500" -> 36500 · "37,5" -> 37500 · "R$1.501" -> (milhar mal transcrito)
"""
import re

UN = {'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'tres': 3, 'três': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7, 'oito': 8,
      'nove': 9, 'dez': 10, 'onze': 11, 'doze': 12, 'treze': 13, 'catorze': 14, 'quatorze': 14, 'quinze': 15, 'dezesseis': 16,
      'dezessete': 17, 'dezoito': 18, 'dezenove': 19, 'vinte': 20, 'trinta': 30, 'quarenta': 40, 'cinquenta': 50, 'sessenta': 60,
      'setenta': 70, 'oitenta': 80, 'noventa': 90, 'cem': 100, 'cento': 100, 'duzentos': 200, 'trezentos': 300, 'quatrocentos': 400,
      'quinhentos': 500, 'seiscentos': 600, 'setecentos': 700, 'oitocentos': 800, 'novecentos': 900, 'meio': 0.5}

def _extenso(palavras):
    """'trinta e oito' -> 38 (até 999). Devolve (valor, quantas palavras usou)."""
    # só junta palavras ligadas por "e" e em ordem decrescente: "trinta e seis" sim; "seis trinta" não
    if not palavras or palavras[0] not in UN or palavras[0] == 'meio': return None, 0
    total = ult = UN[palavras[0]]; usadas = 1
    while usadas + 1 < len(palavras) and palavras[usadas] == 'e' and palavras[usadas + 1] in UN and palavras[usadas + 1] != 'meio' \
            and UN[palavras[usadas + 1]] < ult and (ult >= 100 or ult % 10 == 0):
        ult = UN[palavras[usadas + 1]]; total += ult; usadas += 2
    return total, usadas

def _num(tok):
    t = tok.replace('.', '').replace(',', '.')
    try: return float(t)
    except ValueError: return None

def valores_falados(txt):
    """Lista de valores em reais encontrados no texto, na ordem em que foram falados."""
    s = txt.lower().replace('r$', ' ').replace('-', ' ')
    s = re.sub(r'(\d)\s*mil\b', r'\1 mil', s)
    w = re.findall(r'\d+(?:[.,]\d+)*|[a-zà-ú]+', s)
    out, i = [], 0
    while i < len(w):
        base, n = None, 0
        if re.match(r'\d', w[i]): base, n = _num(w[i]), 1
        else: base, n = _extenso(w[i:])
        if base is None: i += 1; continue
        j = i + n
        if j < len(w) and w[j] == 'mil':
            v = base * 1000; j += 1
            # "36 mil e 500" / "36 e 500" / "trinta e seis mil e quinhentos"
            if j + 1 < len(w) and w[j] == 'e':
                r = _num(w[j + 1]) if re.match(r'\d', w[j + 1]) else _extenso(w[j + 1:])[0]
                if r and r < 1000: v += r; j += 2
            out.append(v); i = j; continue
        # "37,5" dito como milhar ("trinta e sete e meio") / "36 e 500" sem a palavra mil
        if j + 1 < len(w) and w[j] == 'e' and re.match(r'\d', w[j + 1]) and _num(w[j + 1]) in (100, 200, 250, 300, 400, 500, 600, 700, 750, 800, 900) and base < 1000:
            out.append(base * 1000 + _num(w[j + 1])); i = j + 2; continue
        if base and '.' not in w[i] and ',' in w[i] and base < 1000:   # "37,5" = 37.500
            out.append(base * 1000); i = j; continue
        if base and 1000 <= base <= 2000000 and re.match(r'\d', w[i]): out.append(base); i = j; continue
        i = j
    # lance é sempre múltiplo de R$ 100 (incrementos de 500/1.000): valor quebrado é erro de transcrição
    return [int(v) for v in out if 500 <= v <= 2000000 and int(v) % 100 == 0]

def confere(valor_audio, valor_site, tolerancia=0.12):
    """True se o valor falado bate com o lance do site (±12%)."""
    return bool(valor_audio and valor_site and abs(valor_audio - valor_site) <= tolerancia * valor_site)

if __name__ == '__main__':
    for t in ['trinta e oito mil reais, dou-lhe uma', '36 e 500, lá aí que não mais', '37,5 mil, 38 mil', 'R$360 mil é condicional',
              'Trinta e seis, odeutas e seis, trinta e seis mil online', '41,500 eu tenho', '42 mil, e 500, agora 42 e 500',
              'Lote número 66, 150 cavalos', 'R$1.501 é a tabela', '58 mil reais, oferta para o 62, 64 mil reais']:
        print(f'{t!r:60} -> {valores_falados(t)}')
