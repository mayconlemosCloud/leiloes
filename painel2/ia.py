"""A IA faz a análise de cada lote IGUAL à planilha (mesmas colunas, mesmas considerações) e GRAVA pelo CRUD (analise.gravar),
sempre presa ao leilão: ela só recebe os dados DESTE lote deste leilão (ficha do site + FIPE oficial) e só grava nele.

Método (o mesmo usado para montar leiloes_por_leiloeiro_v8.xlsx):
  1. ficha do lote no site da Freitas (LoteDetalhes): km, defeitos declarados, documento, pátio, TAXA do lote (escrita na ficha)
  2. FIPE oficial (veiculos.fipe.org.br, tabela do mês) — a versão precisa conferir com o título
  3. perfil de desconto pelo defeito: limpo 20% · mecânico/elétrico 30% · sinistro/blindado 35% · grave/estrutural 40%
  4. carros chineses: exposição Alta (+5%) / Média (+2%) / Baixa (0) e +3% se o modelo já está caindo
  5. nota 0–10 (defeitos, km, idade, revenda, documento) e opinião curta para USO PRÓPRIO
  6. o banco calcula os lances (bom 70% · médio 85% · máximo) — a IA nunca escreve valores de lance
Credenciais: ANTHROPIC_API_KEY (SDK) ou, se não houver, o `claude` (Claude Code) instalado no PC.
"""
import json, os, re, shutil, subprocess, sys, threading, time
import db, freitas, fipe_est, analise

MODELO = 'claude-opus-5-5'
D = os.path.dirname(os.path.abspath(__file__))
status = {}            # (leilao, lote) -> {'estado': 'gerando'|'pronto'|'erro', 'msg', 'quando'}
_fila = {}             # leilao -> {'total','feitos','erros','rodando'}
_trava = threading.Lock()

PERFIS = list(analise.PREMISSAS['perfis'])
ESQUEMA = {
    'type': 'object',
    'properties': {
        'carro': {'type': 'string', 'description': analise.CAMPOS['carro'][2]},
        'tipo': {'type': 'string', 'enum': ['Passeio', 'SUV', 'Caminhonete', 'Moto', 'Caminhão']},
        'km': {'type': ['number', 'null'], 'description': 'km da ficha; null se não informada'},
        'nota': {'type': 'number', 'description': analise.CAMPOS['nota'][2]},
        'opiniao': {'type': 'string', 'description': analise.CAMPOS['opiniao'][2]},
        'revenda': {'type': 'string', 'enum': ['Alta', 'Média', 'Baixa']},
        'defeitos': {'type': 'string', 'description': analise.CAMPOS['defeitos'][2]},
        'gravidade': {'type': 'string', 'enum': ['Bom', 'Leve', 'Mecânico/elétrico', 'Estrutural', 'Grave (motor)']},
        'documento': {'type': 'string', 'description': analise.CAMPOS['documento'][2]},
        'patio': {'type': 'string'},
        'taxa': {'type': ['number', 'null'], 'description': 'soma das despesas escritas na ficha (operacional + logística); null se não achar'},
        'perfil_desconto': {'type': 'string', 'enum': PERFIS},
        'fipe_confere': {'type': 'boolean', 'description': 'a versão FIPE informada é a do veículo do lote?'},
    },
    'required': ['carro', 'tipo', 'km', 'nota', 'opiniao', 'revenda', 'defeitos', 'gravidade', 'documento', 'patio', 'taxa', 'perfil_desconto', 'fipe_confere'],
    'additionalProperties': False,
}

def _dados():
    p = os.path.join(D, '..', 'dados')
    if p not in sys.path: sys.path.insert(0, p)

def coletar(lid, n):
    """tudo o que a IA pode usar sobre ESTE lote (nada de outros leilões)."""
    lote = db.con().execute('SELECT titulo, ano, status, valor FROM lotes WHERE leilao=? AND lote=?', (lid, n)).fetchone()
    if not lote: return {'erro': f'o lote {n} não existe no leilão {lid}'}
    l = dict(lote, leilao=lid, lote=n)
    veic = fipe_est.tipo_veiculo(l['titulo'])
    fipe = None
    try:
        if veic == 'carro':
            _dados(); import bt_fipe
            f = bt_fipe.match(l['titulo'], int(l['ano'].split('/')[-1]))
            if f and f.get('now'): fipe = {'modelo': f['modelo'], 'valor': f['now'], 'confere_titulo': fipe_est.modelo_confere(l['titulo'], f['modelo'])}
        else:
            f = fipe_est.fipe_tipo(l['titulo'], l['ano'], veic)
            if f: fipe = {'modelo': f['modelo'], 'valor': f['now'], 'confere_titulo': True}
    except Exception as e:
        fipe = {'erro': str(e)[:120]}
    try: ficha = freitas.detalhes(lid, n)
    except Exception as e: ficha = f'(ficha indisponível agora: {str(e)[:120]})'
    lei = db.leilao(lid) or {}
    return dict(lote=l, veiculo=veic, fipe=fipe, ficha=ficha, leilao_nome=lei.get('nome'), link=freitas.link_lote(lid, n))

def _prompt(info):
    l, f = info['lote'], info['fipe'] or {}
    fipe_txt = f'"{f["modelo"]}" = R$ {f["valor"]:,.0f}'.replace(',', '.') if f.get('valor') else 'não encontrada'
    return f"""Você preenche UMA linha da planilha de análise de leilão de veículos de banco/financeira (Freitas Leiloeiro, SP).
O comprador quer o veículo para USO PRÓPRIO (mora no RJ). Responda em português do Brasil, frases simples e curtas.
Use SOMENTE as informações abaixo (deste lote, deste leilão). Se algo não estiver na ficha, escreva "não informado" — não invente.

Leilão {l['leilao']} ({info.get('leilao_nome') or ''}) · Lote {l['lote']}: {l['titulo']} · ano {l['ano']} · situação no site: {l['status']}
FIPE oficial encontrada: {fipe_txt}

Como preencher (mesmas regras da planilha):
- perfil_desconto: "{PERFIS[0]}" se não há defeito sério (financiamento/locadora); "{PERFIS[1]}" para arrefecimento, correia, airbag, injeção,
  elétrica, ferrugem, câmbio, motor não original; "{PERFIS[2]}" para sinistro recuperado ou blindado; "{PERFIS[3]}" para motor (biela, cabeçote,
  alagamento, motor faltando) ou dano estrutural (longarina, monobloco).
- gravidade: Bom / Leve (para-brisa, sem chave, estepe, etiquetas) / Mecânico/elétrico / Estrutural / Grave (motor).
- taxa: some os valores de despesas/taxas do lote escritos na ficha (operacional, pátio, logística). Se não houver, null.
- nota 0–10: defeitos, km, idade, facilidade de revenda e documento. NÃO depende do lance.
- opinião: diga se vale disputar e por quê. Não calcule lances: o sistema calcula pela regra.
- fipe_confere: false se a versão FIPE acima não for o mesmo modelo/motor do lote.
Nunca considere frete, transferência nem reparo.

Ficha do lote no site (texto bruto):
<ficha>
{info['ficha']}
</ficha>"""

def _chamar_sdk(prompt):
    import anthropic
    client = anthropic.Anthropic()
    r = client.messages.create(model=MODELO, max_tokens=4000, output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': ESQUEMA}},
                               messages=[{'role': 'user', 'content': prompt}])
    if r.stop_reason == 'refusal': raise RuntimeError('a IA recusou a análise')
    return json.loads(next(b.text for b in r.content if b.type == 'text'))

def _chamar_cli(prompt):
    exe = shutil.which('claude')
    if not exe: raise RuntimeError('sem ANTHROPIC_API_KEY e sem o Claude Code instalado')
    texto = prompt + '\n\nResponda APENAS com um objeto JSON com as chaves: ' + ', '.join(ESQUEMA['required']) + \
        f'. perfil_desconto deve ser exatamente um de: {PERFIS}.'
    p = subprocess.run([exe, '-p', '--output-format', 'json', '--model', 'opus', '--max-turns', '1'], input=texto, capture_output=True,
                       text=True, encoding='utf-8', timeout=300, cwd=os.environ.get('TEMP') or None)
    try: d = json.loads(p.stdout)
    except ValueError: raise RuntimeError(f'resposta inválida do claude: {(p.stdout or p.stderr)[:150]}')
    if d.get('is_error'):
        msg = str(d.get('result') or d.get('terminal_reason'))
        if 'authenticate' in msg.lower() or 'oauth' in msg.lower():
            msg = 'login do Claude Code vencido: abra um terminal, rode "claude" e faça /login (ou defina ANTHROPIC_API_KEY)'
        raise RuntimeError(msg[:200])
    m = re.search(r'\{.*\}', d.get('result') or '', re.S)
    if not m: raise RuntimeError('a IA não devolveu JSON')
    return json.loads(m.group(0))

def chamar_ia(prompt):
    if os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'): return _chamar_sdk(prompt)
    return _chamar_cli(prompt)

def linha(info, r):
    """resposta da IA + FIPE + carros chineses -> colunas da planilha (o banco calcula os lances)."""
    _dados(); import chines
    f = info['fipe'] or {}
    d = {k: r.get(k) for k in ('carro', 'tipo', 'km', 'nota', 'opiniao', 'revenda', 'defeitos', 'gravidade', 'documento', 'patio', 'taxa', 'perfil_desconto')}
    d['ano'] = info['lote']['ano']
    d['desconto_total'] = None          # a IA segue o perfil + chineses (apaga desconto manual/estimado antigo)
    d['leilao_data'] = info.get('leilao_nome')
    aviso = None
    if f.get('valor') and r.get('fipe_confere', True) and f.get('confere_titulo', True):
        d.update(fipe=f['valor'], modelo_fipe=f['modelo'])
    else:
        aviso = 'sem FIPE confiável para este lote: o sistema não calcula lance' + (f' (FIPE achou "{f["modelo"]}")' if f.get('modelo') else '')
    tipo_ch = {'Caminhonete': 'Caminhonete', 'SUV': 'SUV'}.get(d['tipo'], 'Passeio')
    exp, caindo, txt, _ = chines.analisar(d['carro'] or info['lote']['titulo'], tipo_ch, int(info['lote']['ano'].split('/')[-1]), None)
    txt = txt.replace('Modelo/versão não é mais vendido 0 km (fora de linha): a revenda depende só do mercado de usados.',
                      'Sem histórico de 6 meses da FIPE/0 km deste modelo aqui.')
    d.update(exposicao_chineses=exp, ja_caindo=caindo, chineses_texto=txt)
    if d['tipo'] in ('Moto', 'Caminhão'): d.update(exposicao_chineses='Baixa', ja_caindo='Não', chineses_texto='não se aplica')
    return d, aviso

# ================= ANÁLISE EM ETAPAS =================
# Cada etapa grava no banco ASSIM QUE TERMINA (a página já mostra a FIPE e os lances enquanto o resto é feito).
# Se uma etapa falha, as outras continuam: nada trava a análise. O passo a passo fica em status[(leilao, lote)]['passos'].
usar_ia = {'ligada': os.environ.get('PAINEL_IA', '0') == '1'}   # etapa de IA é opcional (pode ter custo); as regras são grátis

def _passo(st, nome):
    p = {'nome': nome, 'estado': 'andando', 'msg': '', 'quando': time.time()}
    st['passos'].append(p); st['msg'] = nome + '…'
    return p

def analisar(lid, n, st=None):
    import regras
    _dados(); import chines
    st = st if st is not None else {'estado': 'gerando', 'passos': [], 'msg': '', 'quando': time.time()}
    lote = db.con().execute('SELECT titulo, ano, status FROM lotes WHERE leilao=? AND lote=?', (lid, n)).fetchone()
    if not lote: raise RuntimeError(f'o lote {n} não existe no leilão {lid}')
    titulo, ano, situacao = lote['titulo'], lote['ano'], lote['status']
    veic = fipe_est.tipo_veiculo(titulo)
    tipo = {'moto': 'Moto', 'caminhao': 'Caminhão'}.get(veic)
    lei = db.leilao(lid) or {}
    avisos = []          # avisos se acumulam entre as etapas (uma etapa não apaga o aviso da outra)
    def gravar(d, aviso=None):
        if aviso and aviso not in avisos: avisos.append(aviso)
        return analise.gravar(lid, n, d, origem='auto', autor='análise por regras', aviso='; '.join(avisos) or None)
    falhas = []

    def etapa(nome, fn):
        p = _passo(st, nome)
        try:
            r = fn() or ''
            p.update(estado='ok', msg=r)
        except Exception as e:
            p.update(estado='erro', msg=str(e)[:200]); falhas.append(nome)

    # 1) o básico do site (já aparece na hora)
    def e1():
        gravar({'ano': ano, 'leilao_data': lei.get('nome'), 'tipo': tipo, 'desconto_total': None})
        return f'{titulo} · {ano} · {situacao.lower()}'
    etapa('dados do lote no site', e1)

    # 2) FIPE oficial (com a FIPE gravada, os lances já saem calculados)
    fipe = {}
    def e2():
        if veic == 'carro':
            import bt_fipe
            f = bt_fipe.match(titulo, int(ano.split('/')[-1]))
            if f and f.get('now'): fipe.update(modelo=f['modelo'], valor=f['now'])
        else:
            f = fipe_est.fipe_tipo(titulo, ano, veic)
            if f: fipe.update(modelo=f['modelo'], valor=f['now'])
        aviso = None
        if veic == 'carro' and (not fipe or not fipe_est.modelo_confere(titulo, fipe['modelo'])):
            # a 1ª versão achada não confere com o título: procura entre as versões parecidas uma que confira
            primeira = fipe.get('modelo')
            ops = [o for o in fipe_est.opcoes(titulo, ano) if o['confere']]
            if ops:
                fipe.update(modelo=ops[0]['modelo'], valor=ops[0]['valor'])
                aviso = f'versão FIPE escolhida entre {len(ops)} parecida(s){" (a 1ª achada era " + primeira + ")" if primeira else ""}: confira'
        if not fipe: raise RuntimeError('não achei este veículo na tabela FIPE — escolha a versão ou digite a FIPE')
        if not fipe_est.modelo_confere(titulo, fipe['modelo']):
            gravar({'fipe': None, 'modelo_fipe': None}, aviso=f'FIPE achou "{fipe["modelo"]}", que não confere com o título: escolha a versão certa')
            raise RuntimeError(f'FIPE achou "{fipe["modelo"]}", que não confere com o título — escolha a versão certa')
        gravar({'fipe': fipe['valor'], 'modelo_fipe': fipe['modelo'], 'carro': fipe['modelo'].title()}, aviso=aviso)
        return f'{fipe["modelo"]} = R$ {fipe["valor"]:,.0f}'.replace(',', '.') + (' (confira a versão)' if aviso else '')
    etapa('FIPE oficial', e2)

    # 3) ficha do lote: km, taxa, pátio, documento, defeitos -> perfil de desconto
    ficha = {}
    def e3():
        ficha.update(regras.ler_ficha(freitas.detalhes(lid, n)))
        cat, perf = regras.perfil(ficha['obs'], situacao, titulo)
        ficha['cat'] = cat
        gravar({k: ficha.get(k) for k in ('km', 'taxa', 'patio', 'documento', 'defeitos')} | {'gravidade': cat, 'perfil_desconto': perf})
        falta = [x for x in ('km', 'taxa') if ficha.get(x) is None]
        return f'{cat.lower()} → {perf.replace("Desconto – ", "").lower()}' + (f' · ficha sem {", ".join(falta)}' if falta else '')
    etapa('ficha do lote (defeitos, taxa, km, documento)', e3)

    # 4) carros chineses
    def e4():
        if tipo in ('Moto', 'Caminhão'):
            gravar({'exposicao_chineses': 'Baixa', 'ja_caindo': 'Não', 'chineses_texto': 'não se aplica'}); return 'não se aplica'
        r = analise.ler(lid, n) or {}
        exp, caindo, txt, _ = chines.analisar(r.get('carro') or titulo, 'SUV' if 'SUV' in (r.get('tipo') or '') else 'Passeio', int(ano.split('/')[-1]), None)
        txt = txt.replace('Modelo/versão não é mais vendido 0 km (fora de linha): a revenda depende só do mercado de usados.', 'Sem histórico de 6 meses da FIPE/0 km deste modelo aqui.')
        gravar({'exposicao_chineses': exp, 'ja_caindo': caindo, 'chineses_texto': txt})
        return f'exposição {exp.lower()}'
    etapa('carros chineses', e4)

    # 5) nota e opinião pelas regras da planilha (grátis)
    def e5():
        r = analise.ler(lid, n) or {}
        nota, txt, liq = regras.nota_opiniao(ficha, r.get('carro') or titulo, ano, r.get('fipe'), r.get('olx_mediana'), r.get('olx_n'))
        gravar({'nota': nota, 'opiniao': txt, 'revenda': liq})
        return f'nota {nota}'
    etapa('nota e opinião (regras da planilha)', e5)

    # 6) IA (opcional): revisa nota, opinião e perfil lendo a ficha
    if usar_ia['ligada']:
        def e6():
            info = coletar(lid, n)
            r = chamar_ia(_prompt(info))
            d, aviso = linha(info, r)
            d = {k: v for k, v in d.items() if k in ('nota', 'opiniao', 'revenda', 'gravidade', 'perfil_desconto', 'carro', 'tipo') and v not in (None, '')}
            analise.gravar(lid, n, d, origem='ia', autor=MODELO, aviso=aviso)
            return 'opinião revisada pela IA'
        etapa('opinião da IA', e6)

    st['estado'] = 'pronto'
    st['msg'] = 'análise completa' if not falhas else f'pronta, mas faltou: {", ".join(falhas)}'
    return analise.ler(lid, n)

def _rodar(lid, n):
    st = status[(lid, n)]
    try:
        analisar(lid, n, st)
    except Exception as e:
        st.update(estado='erro', msg=str(e)[:250])
    st['quando'] = time.time()

def pedir(lid, n):
    with _trava:
        s = status.get((lid, n))
        if s and s['estado'] == 'gerando': return s
        status[(lid, n)] = s = {'estado': 'gerando', 'msg': 'começando…', 'passos': [], 'quando': time.time()}
    threading.Thread(target=_rodar, args=(lid, n), daemon=True).start()
    return s

def pedir_todos(lid):
    """analisa, um por vez e devagar (a Freitas bloqueia excesso), todos os lotes deste leilão que ainda não têm análise."""
    with _trava:
        f = _fila.get(lid)
        if f and f['rodando']: return f
        faltam = [l['lote'] for l in db.lotes(lid) if l['origem'] in ('sem', 'fipe')]
        f = _fila[lid] = {'total': len(faltam), 'feitos': 0, 'erros': 0, 'rodando': True, 'msg': ''}
    def rodar():
        for n in faltam:
            status[(lid, n)] = {'estado': 'gerando', 'msg': 'na fila da análise do leilão', 'passos': [], 'quando': time.time()}
            _rodar(lid, n)
            f['feitos'] += 1
            if status[(lid, n)]['estado'] == 'erro' or 'faltou' in status[(lid, n)]['msg']:
                f['erros'] += 1; f['msg'] = f'lote {n}: ' + status[(lid, n)]['msg']
            time.sleep(5)            # no máx. ~12 fichas/min no site da Freitas
        f['rodando'] = False
    threading.Thread(target=rodar, daemon=True).start()
    return f

def fila_status(lid):
    return _fila.get(lid)
