import json, os, sys, time
sys.path.insert(0, '.')
import bt_fipe as bf
src = open('bt_fipe.py', encoding='utf-8').read()
L = json.load(open('bt_8199.json', encoding='utf-8')); F = json.load(open('bt_fipe.json', encoding='utf-8'))
miss = [r for r in L if not (F.get(str(r['lote'])) or {}).get('now') and len(r['tit']) < 60]
print('faltam', len(miss), flush=True)
# remove entradas de erro do cache para tentar de novo
for k in [k for k, v in bf.cache.items() if isinstance(v, dict) and 'erro' in v]: del bf.cache[k]
ok = 0
for i, r in enumerate(miss):
    y = int(r['ano'].split('/')[1])
    try:
        m = bf.match(r['tit'], y)
    except Exception as e:
        m = None
    if m and m.get('now'):
        F[str(r['lote'])] = m; ok += 1
    print(i, r['tit'], '->', (m or {}).get('modelo'), (m or {}).get('now'), flush=True)
    if i % 10 == 0:
        bf.save(); json.dump(F, open('bt_fipe.json', 'w', encoding='utf-8'), ensure_ascii=False)
bf.save(); json.dump(F, open('bt_fipe.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('achou', ok, 'total com FIPE', sum(1 for v in F.values() if v and v.get('now')))
