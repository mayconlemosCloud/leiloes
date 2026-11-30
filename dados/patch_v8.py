import os, re
D = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(D, 'build_v7.py'), encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert a in s, a[:110]
    s = s.replace(a, b)

PERFIS = [('Desconto – Carro limpo', 0.25, 'Financiamento ou locadora, sem defeito sério. Para USO PRÓPRIO: o documento não fica marcado como leilão.'),
          ('Desconto – Defeito mecânico/elétrico', 0.30, 'Arrefecimento, correia, airbag, injeção, ferrugem, elétrica etc.'),
          ('Desconto – Sinistro recuperado ou blindado', 0.35, 'Sinistro fica no histórico; seguro e revenda mais difíceis.'),
          ('Desconto – Defeito grave ou estrutural', 0.40, 'Motor (biela, cabeçote, alagamento) ou dano estrutural: a conta não inclui o conserto, a margem vem do desconto.')]
# 1) premissas
rep(" ('Desvalorização por ser carro de leilão', 0.30, '0%', 'O carro de leilão vale ~30% menos que um igual do mercado. O lance máximo é o mercado menos esse desconto.'),\n",
    ''.join(f" ({p[0]!r}, {p[1]}, '0%', {p[2]!r}),\n" for p in PERFIS))
# 2) referências às premissas (desloca 3 linhas; B3 vira desconto do carro)
for old, new in [(9, 12), (8, 11), (7, 10), (6, 9), (5, 8), (4, 7)]:
    s = s.replace(f'Premissas!$B${old}', f'Premissas!$B${new}')
s = s.replace('Premissas!$B$3', 'AK{i}')
# 3) notas
rep("""notes = ['FIPE = 100% (valor do carro que NÃO é de leilão). "30% a menos" = 30% da FIPE. "FIPE - 30%" = valor do carro de leilão (o máximo que você quer gastar no total).',""",
    """notes = ['FIPE = 100% (valor do carro que NÃO é de leilão). Cada carro recebe um desconto conforme o perfil (linhas 3 a 6): carro limpo 25%, defeito mecânico 30%, sinistro/blindado 35%, defeito grave/estrutural 40%.',
 'FIPE menos o desconto = valor do carro de leilão (o máximo que você quer gastar no total). Para mudar o desconto de UM carro, abra as colunas escondidas (+) e troque a coluna AK.',""")
rep("""'LANCE MÁXIMO = o lance que, somado aos custos do leilão, dá exatamente o valor "FIPE - 30%". Ex.: FIPE-30% = 50 mil e custos = 10 mil -> lance máximo = 40 mil.',""",
    """'LANCE MÁXIMO = o lance que, somado aos custos do leilão, dá exatamente "FIPE menos o desconto". Ex.: valor de leilão = 50 mil e custos = 10 mil -> lance máximo = 40 mil.',""")
rep("""'Frete e reparo NÃO entram. A coluna "OLX - 30%" é só para comparar. Sem FIPE, usa a mediana da OLX.',""",
    """'Frete, transferência e reparo NÃO entram. A coluna "OLX menos desconto" é só para comparar. Sem FIPE, usa a mediana da OLX.',""")
rep("for i, t in enumerate(notes, start=15)", "for i, t in enumerate(notes, start=15)")
rep("P['A23'] = 'Fontes'; P['A23'].font = bold", "P['A24'] = 'Fontes'; P['A24'].font = bold")
rep("for i, t in enumerate(fontes, start=24)", "for i, t in enumerate(fontes, start=25)")
# 4) colunas
rep("('W', '30% a menos (R$)'), ('X', 'FIPE - 30% (R$)'), ('Y', 'OLX - 30% (R$)')",
    "('W', 'Desconto de leilão (R$)'), ('X', 'FIPE menos desconto = valor de leilão (R$)'), ('Y', 'OLX menos desconto (R$)')")
rep("('AJ', 'Nº anúncios OLX')]", "('AJ', 'Nº anúncios OLX'), ('AK', 'Desconto do carro (%) – pode editar'), ('AL', 'Perfil de desconto')]")
rep("('AG', 'AJ', 'NÚMEROS (uso interno)', '7F7F7F')]", "('AG', 'AL', 'NÚMEROS E DESCONTO DO CARRO', '7F7F7F')]")
rep("ws.column_dimensions.group('AG', 'AJ', hidden=True, outline_level=1)", "ws.column_dimensions.group('AG', 'AL', hidden=True, outline_level=1)")
rep("ws.auto_filter.ref = f'A{HR}:AJ{last}'", "ws.auto_filter.ref = f'A{HR}:AL{last}'")
rep("        put('AJ', r['olxn'], blue)",
    """        put('AJ', r['olxn'], blue)
        _u = (r['obs'] or '').upper()
        if r['cat'] in ('Grave (motor)', 'Estrutural') or 'MOTOR FALTANDO' in _u: _perf = 'Desconto – Defeito grave ou estrutural'
        elif 'SINISTRO RECUPERADO' in _u or 'BLIND' in _u or 'BLIND' in nome.upper(): _perf = 'Desconto – Sinistro recuperado ou blindado'
        elif r['cat'] == 'Mecânico/elétrico': _perf = 'Desconto – Defeito mecânico/elétrico'
        else: _perf = 'Desconto – Carro limpo'
        c = put('AK', f'=IFERROR(INDEX(Premissas!$B$3:$B$6,MATCH(AL{i},Premissas!$A$3:$A$6,0)),Premissas!$B$4)', Font(name=AR, bold=True, color='0000FF'), '0%', center, PatternFill('solid', fgColor='FFFF00'))
        put('AL', _perf, Font(name=AR, size=9))""")
# 5) textos
rep('de folga até o valor de carro de leilão (FIPE − 30%).")', 'de folga até o valor de carro de leilão (FIPE − "&FIXED(AK{i}*100,0)&"%).")')
rep('(lance + 5% + taxa) = FIPE − 30%. Acima disso', '(lance + 5% + taxa) = FIPE − "&FIXED(AK{i}*100,0)&"% ("&MID(AL{i},12,40)&"). Acima disso')
rep("Comment('Lance máximo = (FIPE - 30%) menos os custos do leilão (taxa do lote + 5% de comissão). Lance + custos = FIPE - 30%.', 'Análise')",
    "Comment('Lance máximo = (FIPE menos o desconto do carro) menos os custos do leilão (taxa do lote + 5% de comissão). Desconto: limpo 25%, mecânico 30%, sinistro/blindado 35%, grave/estrutural 40% (aba Premissas).', 'Análise')")
rep("'5) As contas (FIPE, 30%, OLX, custos) estão escondidas à direita: clique no \"+\" em cima das colunas para ver.',",
    "'5) As contas (FIPE, desconto, OLX, custos) estão escondidas à direita: clique no \"+\" em cima das colunas para ver. O desconto de cada carro fica na coluna AK (amarela).',")
rep("'6) Premissas (30% de desconto, 5% de comissão, limites das fases) ficam na aba \"Premissas\".',",
    "'6) Desconto por perfil (uso próprio): carro limpo 25%, defeito mecânico 30%, sinistro/blindado 35%, grave/estrutural 40%. Muda na aba \"Premissas\".',")
assert 'Premissas!$B$3:$B$6' in s
open(os.path.join(D, 'build_v8.py'), 'w', encoding='utf-8').write(s)
print('ok', s.count('AK{i}'))
