import os, json
D = os.path.dirname(os.path.abspath(__file__))
def edit(fn, pairs):
    p = os.path.join(D, fn); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert a in s, (fn, a[:90]); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)

# 1, 5) FIPE corrigida
f = json.load(open(os.path.join(D, 'fipe_new.json'), encoding='utf-8'))
f['S29249-2830932'] = {'modelo': 'Tiggo 8 TXS 1.6 TGDi Aut.', 'valor': 121489.0, 'ref': 'novembro de 2026', 'cands': 1}
f['F8208-69'] = {'modelo': 'QQ 1.0 Look 12V Flex 5p', 'valor': 32507.0, 'ref': 'novembro de 2026', 'cands': 1}
json.dump(f, open(os.path.join(D, 'fipe_new.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# 6, 7) OLX que misturou versões -> descartar
o = json.load(open(os.path.join(D, 'olx_results.json'), encoding='utf-8'))
for k in ('amarok se 4x4 2019', 'versa v-drive 2021'):
    o[k] = {'n': 0, 'med': None}
json.dump(o, open(os.path.join(D, 'olx_results.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# build: categorias (3 granizo, 8 injeção, 10 ferrugem), Versa Unique (4), func (lote 221)
edit('build_v5.py', [
 ("GRAVE = r'BIELA|QUEIMANDO|CABECOTE|AGUA NO CARTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|INJEÇÃO DANIFICADO|MOTOR DANIFICADO|BATENDO VALVULAS'",
  "GRAVE = r'BIELA|QUEIMANDO|CABECOTE|AGUA NO CARTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|MOTOR DANIFICADO|BATENDO VALVULAS'"),
 ("ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|GRANIZO|AMASSADO'",
  "ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|AMASSADO'"),
 ("MEC = r'ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|ESCAPAMENTO|AIR BAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL'",
  "MEC = r'ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|ESCAPAMENTO|AIR BAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL|INJEÇÃO|GRANIZO|FERRUGEM|ENFERRUJADO'"),
 ("LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|FERRUGEM|ENFERRUJADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'",
  "LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'"),
 ("    fp = VIP_FIPE[str(lote)]\n", "    fp = dict(VIP_FIPE[str(lote)])\n    if lote == 113: fp = {'valor': 'R$ 48.386,00', 'modelo': 'VERSA UNIQUE 1.6 16V Flex 4p Mec.'}; obs = obs.replace('. FIPE usou a versão SV 1.6 (aproximada)', '')\n"),
 ("        olx=om, olxn=on, fator=fat, motivo=mot, desp=1900, uf='SP', link='https://www.vipleiloes.com.br/evento/anuncio/' + slug))",
  "        olx=om, olxn=on, fator=fat, motivo=mot, desp=1900, uf='SP', func=func, link='https://www.vipleiloes.com.br/evento/anuncio/' + slug))"),
])

# opiniao: textos e notas
edit('opiniao.py', [
 ("(r'MISTURANDO', 'óleo misturando com água'), (r'INJEÇÃO', 'injeção eletrônica danificada'), (r'MOTOR DANIFICADO', 'motor danificado'),",
  "(r'MISTURANDO', 'óleo misturando com água'), (r'MOTOR DANIFICADO', 'motor danificado'),"),
 ("           (r'GRANIZO', 'lataria marcada por granizo')]",
  "           (r'GRANIZO', 'lataria marcada por granizo'), (r'INJEÇÃO', 'injeção eletrônica danificada (R$ 1 a 4 mil)'),\n           (r'FERRUGEM|ENFERRUJADO', 'ferrugem no chassi (pode exigir remarcação e reparo)')]"),
 ("(r'CADASTRAMENTO', 'nº do motor precisa ser cadastrado'), (r'FERRUGEM|ENFERRUJADO', 'pontos de ferrugem no chassi'),",
  "(r'CADASTRAMENTO', 'nº do motor precisa ser cadastrado'),"),
 ("    elif cat == 'Não ligou / sem info':\n        nota -= 0.5; partes.append('Não ligou ao entrar no pátio (pode ser só bateria, mas confirme na visita)')",
  "    elif cat == 'Não ligou / sem info':\n        nota -= 0.5\n        partes.append('Sem informação se liga (confirme na visita)' if not r.get('func') else 'Não ligou ao entrar no pátio (pode ser só bateria, mas confirme na visita)')"),
 ("        d = achar(obs, MEC_TXT) + achar(obs, LEVE_TXT); nota -= 1.5; partes.append('Atenção: ' + ', '.join(d))",
  "        d = achar(obs, MEC_TXT) + achar(obs, LEVE_TXT); nota -= 1.5; partes.append('Atenção: ' + ', '.join(d))\n        if re.search(r'CORREIA|AIR BAG', u): nota -= 1; partes.append('correia rompida pode ter empenado válvulas / airbag acionado indica batida forte' if 'CORREIA' in u and 'AIR BAG' in u else ('correia rompida pode ter empenado válvulas' if 'CORREIA' in u else 'airbag avariado costuma indicar batida forte'))"),
 ("    if 'LOCADORA' in u or 'LOCALIZA' in u or 'locadora' in (r.get('motivo') or ''):\n        partes.append('Ex-Localiza: costuma ter revisão em dia, mas rodou como carro de aluguel')",
  "    if 'LOCALIZA' in u or 'locadora' in (r.get('motivo') or '').lower() and r.get('desp') == 1900:\n        partes.append('Ex-Localiza: costuma ter revisão em dia, mas rodou como carro de aluguel')\n    elif 'LOCADORA' in u:\n        partes.append('Ex-locadora: rodou como carro de frota')"),
 ("    idade = max(1, 2026 - ano_mod + 1); pa = km / idade", "    idade = max(1.5, 2026 - ano_mod + 1); pa = km / idade"),
 ("    if km >= 150000 or pa >= 28000: return f'km alto ({k})', -2\n    if km >= 110000 or pa >= 20000: return f'km acima da média ({k})', -0.5",
  "    if km >= 100000 or pa >= 28000: return f'km alto ({k})', -2\n    if km >= 70000 or pa >= 20000: return f'km acima da média ({k})', -0.5"),
 ("    else: ab = 'Eu evitaria.'; acao = 'Só para quem é mecânico ou quer peças; nunca passe do lance bom.'",
  "    elif cat in ('Grave (motor)', 'Estrutural') or 'MOTOR FALTANDO' in u: ab = 'Eu evitaria.'; acao = 'Só para quem é mecânico ou quer peças; nunca passe do lance bom.'\n    else: ab = 'Eu não priorizaria.'; acao = 'Só vale se sair muito barato (na faixa de lance bom) e depois de ver no pátio.'"),
])
print('ok')
