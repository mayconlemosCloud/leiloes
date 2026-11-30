import json, os, sys, statistics as st
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import fipe_match as fm
H = json.load(open(os.path.join(D, 'hist_freitas.json'), encoding='utf-8'))
skip = {(8199, 59), (8199, 119), (8201, 117)}  # versões aproximadas demais
rows = []
for aid, lote, tit, ano, preco, lb, st_ in H:
    if (aid, lote) in skip: continue
    r = fm.match(tit, ano)
    if 'valor' not in r: continue
    f = r['valor']
    maxl = max(0, (f * 0.7 - 2350) / 1.05)
    rows.append((aid, lote, tit, ano, preco, st_, f, preco / f, preco / maxl if maxl else 0, r['modelo']))
for s, lab in (('V', 'VENDIDO'), ('C', 'CONDICIONAL (maior lance, aguardando o banco aceitar)')):
    rr = [x for x in rows if x[5] == s]
    if not rr: continue
    p = [x[7] for x in rr]; q = [x[8] for x in rr]
    print(f'== {lab}: {len(rr)} carros')
    print(f'   preço/FIPE: mediana {st.median(p):.0%}, min {min(p):.0%}, max {max(p):.0%}')
    print(f'   preço/nosso lance máximo: mediana {st.median(q):.0%}; acima do máximo: {sum(1 for v in q if v > 1)} de {len(q)}')
allr = [x for x in rows]
print('TOTAL', len(allr))
for x in sorted(rows, key=lambda x: x[7]):
    print(f'{x[0]}-{x[1]} {x[5]} {x[2]} {x[3]} preço {x[4]:,.0f} FIPE {x[6]:,.0f} = {x[7]:.0%} | vs máx {x[8]:.0%}')
