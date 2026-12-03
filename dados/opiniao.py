import re

BRANDS = [('CHEV', 'Chevrolet'), ('GM/', 'Chevrolet'), ('VW', 'VW'), ('FIAT', 'Fiat'), ('FORD', 'Ford'), ('RENAULT', 'Renault'),
          ('HYUNDAI', 'Hyundai'), ('NISSAN', 'Nissan'), ('TOYOTA', 'Toyota'), ('JEEP', 'Jeep'), ('CITROEN', 'Citroën'), ('PEUGEOT', 'Peugeot'),
          ('CHERY', 'Chery'), ('RAM', 'RAM'), ('LR ', 'Land Rover'), ('VOLVO', 'Volvo'), ('HONDA', 'Honda')]
FIX = {'Ltz': 'LTZ', 'Lt': 'LT', 'Ls': 'LS', 'Tsi': 'TSI', 'Xei': 'XEi', 'Se': 'SE', 'Hb20': 'HB20', 'Hb20S': 'HB20S', 'Tb': 'Turbo', 'Xs': 'XS',
       'T270': 'T270', 'Gtdi': 'GTDI', 'Fwd': 'FWD', 'Awd': 'AWD', 'Cd': 'CD', 'Tdi': 'TDI', 'Mpi': 'MPI', 'Rebel': 'Rebel', 'Velar': 'Velar',
       'Xc': 'XC', 'Sel': 'SEL', 'S': 'S', 'R.': '', 'Ka+': 'Ka', 'Long.': 'Longitude', 'Comfort.': 'Comfortline'}
DROP = {'12V', '8V', '16V', '6V', 'FLEX', 'FLEXPOWER', 'FLEXSTART', 'FLEXSTAR', 'FIRE', 'ECONO.FLEX', 'TOTAL', 'T.FLEX', '5P', '4P', '5P.',
        'TIVCT', 'TICVT', 'HI-FLEX', 'HATCH', '4X2', 'DIESEL', 'TB', '200', '170', '252CV', '300CV', '190CV', 'TGDI', '(HIBRÍDO)', '(HIBRIDO)', 'RANGE'}

KEEP = {'LTZ','TSI','TDI','MPI','SEL','XS','HB20','HB20S','T270','GTDI','AWD','FWD','CD','SE','LT','LS','4X4'}

def marca(raw):
    u = raw.upper()
    for k, v in BRANDS:
        if u.startswith(k) or u.startswith('I/' + k) or ('/' not in u[:6] and k in u[:10]):
            return v
    return ''

def nome_limpo(r, src):
    if src == 'VIP' or src == 'Sodré':
        return r['veic']
    fm = r.get('fmod') or ''
    if not fm or fm.startswith('não'):
        return re.sub(r'^I/', '', r['veic']).title()
    turbo = bool(re.search(r'\b(TB|TURBO|TSI|T270|GTDI)\b', fm.upper()))
    toks = []
    for t in fm.replace('SE/SE Plus', 'SE').replace('SE/SE PLUS', 'SE').replace('Sed. Joy/ LS', 'Joy').replace('C./C.Plus/C.Style', 'Comfort').replace('C.Plus/C.Style', 'Comfort').replace('C.Style/C.Plus', 'Comfort').replace('Comf./C.Plus/C.Style', 'Comfort').replace('Mec.', 'manual').replace('Aut.', 'automático').replace(' Eco.', '').split():
        if t.upper() in DROP: continue
        if t == 'Aut': t = 'automático'
        t2 = t.capitalize() if t.isupper() and len(t) >= 3 and t not in KEEP else t
        toks.append(FIX.get(t2, t2))
    n = ' '.join(x for x in toks if x)
    if turbo and 'turbo' not in n.lower() and 'TSI' not in n and 'T270' not in n and 'GTDI' not in n: n = n.replace(' 1.0', ' 1.0 Turbo', 1)
    n = re.sub(r'\s+', ' ', n).replace('Sedan Plus', 'Plus').replace('Onix Sedan', 'Onix Plus').strip()
    m = marca(r['veic'])
    return f'{m} {n}'.strip()

ALTA = r'ONIX|HB20|KWID|MOBI|ARGO|POLO|GOL |GOL$|\bKA\b|COROLLA|COMPASS|TORO|SAVEIRO|T-CROSS|NIVUS|KICKS|CRONOS|VIRTUS|SANDERO|FASTBACK|PULSE|TERA|STRADA|UNO|VOYAGE'
BAIXA = r'QQ|ARRIZO|TIGGO|KANGOO|VELAR|RAM 3500|ELANTRA|JAC|LOGAN AUTHENTIQUE'

def liquidez(nome):
    u = nome.upper()
    if re.search(BAIXA, u): return 'Baixa'
    if re.search(ALTA, u): return 'Alta'
    return 'Média'

def doc_prazo(obs):
    m = re.search(r'(\d+) DIAS ÚTEIS', obs.upper())
    if m and 'DOC' in obs.upper(): return f'{m.group(1)} dias úteis'
    if 'RETIRADA SÓ 7' in obs.upper() or 'SOMENTE SERÃO LIBERADOS' in obs.upper() or 'RETIRADA 7 DIAS' in obs.upper(): return 'Retirada após 7 dias úteis'
    return 'Normal'

LEVE_TXT = [(r'PARA.?BRISA', 'para-brisa danificado'), (r'SEM CHAVE', 'sem chave (cópia sai R$ 500 a 1.500)'), (r'ESTEPE', 'sem estepe'),
            (r'SELO|ETIQ', 'falta selo/etiqueta de identificação (vistoria pode pedir)'), (r'KIT G', 'tem kit gás para regularizar'),
            (r'CADASTRAMENTO', 'nº do motor precisa ser cadastrado'),
            (r'AR CONDICIONADO', 'ar-condicionado com defeito'), (r'IPVA, DPVAT', 'IPVA/licenciamento 2026 por sua conta'),
            (r'ALTERAÇÃO NO DOCUMENTO', 'tem alteração no documento (CSV)')]
MEC_TXT = [(r'C[AÂ]MBIO:?[^A-Z]*(AUTOM[AÁ]TICO[^A-Z]*)?DANIFICAD', 'câmbio danificado (R$ 2 a 15 mil)'), (r'ARREFECIMENTO', 'sistema de arrefecimento danificado'), (r'CORREIA', 'correia dentada danificada (não dê partida antes de trocar)'),
           (r'ARRANQUE', 'motor de arranque danificado'), (r'ELÉTRICA', 'parte elétrica com luzes de falha no painel'),
           (r'HIDRAULICO', 'direção hidráulica danificada'), (r'ESCAPAMENTO', 'escapamento danificado'), (r'AIR BAG', 'airbags avariados (repor é caro)'),
           (r'ALAVANCA', 'alavanca do câmbio danificada'), (r'BLINDADO, SEM', 'blindado SEM certificado de blindagem'), (r'MOTOR NÃO ORIGINAL', 'motor não é o original'),
           (r'GRANIZO', 'lataria marcada por granizo'), (r'INJEÇÃO', 'injeção eletrônica danificada (R$ 1 a 4 mil)'),
           (r'FERRUGEM|ENFERRUJADO', 'ferrugem no chassi (pode exigir remarcação e reparo)')]
GRAVE_TXT = [(r'MOTOR E C[AÂ]MBIO DANIFICAD', 'motor e câmbio danificados'), (r'BIELA', 'motor batendo biela'), (r'QUEIMANDO', 'motor queimando óleo'), (r'CABECOTE', 'cabeçote danificado'), (r'AGUA NO CARTER', 'água no cárter'),
             (r'DESMONTADO|PEÇAS DO MOTOR|FALTANDO PECAS', 'motor desmontado/faltando peças'), (r'ALAGAMENTO', 'sinais de alagamento'),
             (r'MISTURANDO', 'óleo misturando com água'), (r'MOTOR:?\s*DANIFICADO|MOTOR DANFICADO', 'motor danificado'),
             (r'INC[ÊE]NDIO', 'veículo de incêndio'), (r'ENCHENTE', 'pegou enchente'), (r'DEPENADO|MOTOR FALTANDO|SEM MOTOR', 'motor faltando peças'),
             (r'VALVULAS', 'motor batendo válvulas')]

def achar(obs, lst):
    u = obs.upper(); out = []
    for rx, t in lst:
        if re.search(rx, u) and t not in out: out.append(t)
    return out

def km_txt(km, ano_mod):
    if not km: return None, 0
    idade = max(1.5, 2026 - ano_mod + 1); pa = km / idade
    k = f'{km:,.0f}'.replace(',', '.')
    if km >= 200000 or pa >= 40000: return f'km muito alto ({k})', -2.5
    if km >= 100000 or pa >= 28000: return f'km alto ({k})', -2
    if km >= 70000 or pa >= 20000: return f'km acima da média ({k})', -0.5
    if pa < 12000: return f'km baixo para o ano ({k})', 0.5
    return f'km normal ({k})', 0

def avaliar(r, src, nome):
    obs = r['obs'] or ''; u = obs.upper(); cat = r['cat']
    ano_mod = int(str(r['ano']).split('/')[-1])
    liq = liquidez(nome)
    nota = 7.0; partes = []
    # estado
    if cat == 'Ligou na entrada':
        nota += 1; partes.append('Ligou ao entrar no pátio')
    elif cat == 'Não ligou / sem info':
        nota -= 0.5
        partes.append('Sem informação se liga (confirme na visita)' if not r.get('func') else 'Não ligou ao entrar no pátio (pode ser só bateria, mas confirme na visita)')
    elif cat == 'Bom':
        nota += 1; partes.append('Nenhum defeito declarado na ficha (mas é vendido sem teste)')
    elif cat == 'Leve':
        d = achar(obs, LEVE_TXT); nota += 0; partes.append('Defeitos leves: ' + ', '.join(d))
    elif cat == 'Mecânico/elétrico':
        d = achar(obs, MEC_TXT) + achar(obs, LEVE_TXT); nota -= 1.5; partes.append('Atenção: ' + ', '.join(d))
        if re.search(r'CORREIA|AIR BAG', u): nota -= 1; partes.append('correia rompida pode ter empenado válvulas / airbag acionado indica batida forte' if 'CORREIA' in u and 'AIR BAG' in u else ('correia rompida pode ter empenado válvulas' if 'CORREIA' in u else 'airbag avariado costuma indicar batida forte'))
    elif cat == 'Estrutural':
        d = achar(obs, MEC_TXT) + achar(obs, LEVE_TXT); nota -= 3
        partes.append('Tem DANO ESTRUTURAL declarado (longarina/painel/soleira): fica no histórico e derruba a revenda' + (('; também ' + ', '.join(d)) if d else ''))
    elif cat == 'Grave (motor)':
        d = achar(obs, GRAVE_TXT); nota -= 5
        partes.append('PROBLEMA GRAVE: ' + (', '.join(d) or 'defeito de motor') + '. Conserto de motor costuma custar de R$ 5 mil a R$ 15 mil')
        if re.search(ESTR_RX, u): partes.append('e ainda tem dano estrutural')
    # VIP: procedência
    if 'SINISTRO RECUPERADO' in u:
        nota -= 2; partes.append('É SINISTRO RECUPERADO: isso consta no documento e reduz a revenda')
    if 'LOCALIZA' in u or 'locadora' in (r.get('motivo') or '').lower() and r.get('desp') == 1900:
        partes.append('Ex-Localiza: costuma ter revisão em dia, mas rodou como carro de aluguel')
    elif 'LOCADORA' in u:
        partes.append('Ex-locadora: rodou como carro de frota')
    if 'MOTOR FALTANDO' in u or 'SEM MOTOR' in u:
        nota -= 4; partes.append('motor faltando peças')
    if 'PAINEL' in u and 'AVARIADO' in u:
        nota -= 0.5; partes.append('painel de instrumentos avariado')
    if 'GNV' in u:
        nota -= 0.5; partes.append('tem GNV (desgasta o motor)')
    # km
    kt, kp = km_txt(r.get('km'), ano_mod)
    if kt: partes.append(kt.capitalize() if not partes else kt); nota += kp
    elif src != 'VIP' or True: pass
    if not r.get('km'): partes.append('km não informado na ficha')
    # idade
    if ano_mod >= 2023: nota += 1
    elif ano_mod <= 2016: nota -= 1
    # liquidez
    if liq == 'Alta': nota += 0.5; partes.append('modelo que revende rápido')
    elif liq == 'Baixa': nota -= 1.5; partes.append('revenda lenta/difícil')
    # marcas e casos
    n = nome.upper()
    if 'FORD' in n: partes.append('Ford parou de fabricar no Brasil: revenda um pouco menor')
    if 'BLIND' in n or 'BLINDADO' in u: nota -= 1; partes.append('blindado: seguro e revenda mais difíceis')
    if 'KANGOO' in n: partes.append('furgão elétrico de carga: pouquíssima procura e bateria sem garantia')
    if 'RAM 3500' in n: partes.append('caminhonete diesel cara: um defeito grave passa fácil de R$ 30 mil; vá ver antes')
    if 'VELAR' in n: nota = 1.5; partes.append('importado de luxo com motor e câmbio desmontados: o reparo pode passar de R$ 50 mil')
    if 'ELANTRA' in n: partes.append('sedã antigo com sinistro: difícil de revender')
    if r.get('uf') == 'PR': partes.append('o carro fica em Curitiba (PR)')
    dp = doc_prazo(obs)
    if dp[0].isdigit() and int(dp.split()[0]) >= 40: nota -= 0.5; partes.append(f'documento demora {dp}')
    # mercado
    f, o, on = r.get('fipe'), r.get('olx'), r.get('olxn') or 0
    if f and o and on >= 10:
        ratio = o / f
        if ratio >= 1.08: partes.append('anúncios na OLX acima da FIPE: mercado aquecido'); nota += 0.5
        elif ratio <= 0.92: partes.append('anúncios na OLX abaixo da FIPE: mercado fraco'); nota -= 0.5
    if not f: partes.append('sem FIPE para esse ano: conta feita pela OLX')
    nota = max(1, min(10, round(nota * 2) / 2))
    # abertura e ação
    if nota >= 8: ab = 'Ótima opção.'; acao = 'Vale disputar; tente fechar na faixa de lance bom ou médio.'
    elif nota >= 6.5: ab = 'Boa opção, com ressalvas.'; acao = 'Pode disputar até o lance médio; visite o pátio se der.'
    elif nota >= 5: ab = 'Arriscado.'; acao = 'Só vale se sair na faixa de lance bom. Visite antes.'
    elif cat in ('Grave (motor)', 'Estrutural') or 'MOTOR FALTANDO' in u: ab = 'Eu evitaria.'; acao = 'Só para quem é mecânico ou quer peças; nunca passe do lance bom.'
    else: ab = 'Eu não priorizaria.'; acao = 'Só vale se sair muito barato (na faixa de lance bom) e depois de ver no pátio.'
    txt = ab + ' ' + '; '.join(p for p in partes if p) + '. ' + acao
    txt = re.sub(r'\s+', ' ', txt).replace('..', '.').replace(';.', '.')
    return nota, txt, liq, dp

ESTR_RX = r'DANOS ESTRUTURAIS|LONGARINA'
