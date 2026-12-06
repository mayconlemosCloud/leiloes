"""Regras puras dos relatórios (sem Django)."""


def achados_do_parecer(p: dict) -> list[dict]:
    """A análise completa do painel atual (parecer_ia) no formato de achados do sistema novo."""

    def item(tipo, titulo, detalhe=''):
        return {'tipo': tipo, 'titulo': str(titulo)[:200], 'detalhe': str(detalhe or '')}

    v = str(p.get('veredito') or '')
    tom = (
        'bom'
        if v.lower().startswith(('vale', 'bom', 'compr'))
        else 'ruim'
        if v.lower().startswith(('evit', 'não', 'nao', 'fuja'))
        else 'aviso'
    )
    out = []
    if v or p.get('resumo'):
        out.append(item(tom, v or 'Resumo', p.get('resumo')))
    fx = p.get('faixa_esperada')
    if isinstance(fx, dict) and fx.get('faixa'):
        nomes = {'otima': 'ótima', 'boa': 'boa', 'apertada': 'apertada', 'no_limite': 'no limite'}
        out.append(
            item('aviso', f'Deve vender na faixa {nomes.get(fx["faixa"], fx["faixa"])}', fx.get('por_que'))
        )
    o = p.get('origem')
    if isinstance(o, dict):
        for a in o.get('alertas') or []:
            out.append(item('ruim', a, o.get('trecho') or o.get('base')))
    if p.get('ate_onde_ir'):
        out.append(item('aviso', 'Até onde ir', p['ate_onde_ir']))
    for r in p.get('riscos') or []:
        out.append(
            item('ruim', r.get('titulo', 'Risco'), r.get('explicacao'))
            if isinstance(r, dict)
            else item('ruim', r)
        )
    for r in p.get('problemas_do_modelo') or []:
        out.append(
            item('aviso', r.get('titulo', 'Problema do modelo'), r.get('explicacao'))
            if isinstance(r, dict)
            else item('aviso', r)
        )
    for r in p.get('pontos_fortes') or []:
        out.append(item('bom', r.get('texto', '')) if isinstance(r, dict) else item('bom', r))
    for x in p.get('pecas') or []:
        if isinstance(x, dict) and x.get('peca'):
            preco = ''
            if x.get('preco_min') is not None:
                preco = f'R$ {x["preco_min"]:,.0f}'.replace(',', '.')
                if x.get('preco_max') not in (None, x['preco_min']):
                    preco += f' a R$ {x["preco_max"]:,.0f}'.replace(',', '.')
            det = ' · '.join(
                t
                for t in (
                    preco or 'sem preço confirmado',
                    '' if x.get('confirmado', True) else 'só suspeita',
                    x.get('link') or '',
                )
                if t
            )
            out.append(item('aviso', f'Peça: {x["peca"]}', det))
    if p.get('custo_reparo_estimado'):
        out.append(item('aviso', 'Custo de reparo estimado', p['custo_reparo_estimado']))
    if pecas_sem_pesquisa(p):
        out.append(
            item(
                'aviso',
                'Conserto sem pesquisa de peças',
                'A IA não listou peças nem disse que não há dano visível. Use "Refazer" pedindo o preço das peças.',
            )
        )
    if p.get('nao_deu_para_ver'):
        out.append(item('aviso', 'Não deu para ver', ' · '.join(map(str, p['nao_deu_para_ver']))))
    if p.get('na_visita'):
        out.append(item('aviso', 'Na visita, confira', ' · '.join(map(str, p['na_visita']))))
    for f in p.get('fotos_vistas') or []:
        if isinstance(f, dict) and f.get('o_que_vi'):
            out.append(item('aviso', f'Foto {f.get("foto", "")}', f['o_que_vi']))
    return out


# ── faixas de revenda (protótipo aprovado em 06/12: design/prototipo-faixas-revenda.html) ──
# A IA traz anúncios com link; a conta é daqui. Percentuais das premissas em % (20 = 20%).

FAIXAS = (
    # chave, nome, como vende, prazo, percentil dos anúncios, premissa de negociação
    ('otima', 'Ótima', 'Pessoa física, sem pressa', '45 a 60 dias', 75, 'neg_otima'),
    ('boa', 'Boa', 'Pessoa física, normal', '~30 dias', 50, 'neg_boa'),
    ('apertada', 'Apertada', 'Precisa vender logo', '~15 dias', 25, 'neg_apertada'),
    ('no_limite', 'No limite', 'Repasse para lojista', '1 a 3 dias', 50, 'neg_limite'),
)
_PERFIS = (
    ('limpo', 'desconto_limpo'),
    ('mec', 'desconto_mecanico'),
    ('sinistr', 'desconto_sinistro'),
    ('blind', 'desconto_sinistro'),
    ('grave', 'desconto_grave'),
    ('estrutur', 'desconto_grave'),
)


def numero(v) -> float | None:
    if isinstance(v, bool):
        return None
    try:
        if isinstance(v, str):
            v = v.replace('R$', '').strip().replace('.', '').replace(',', '.')
        n = float(v)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def percentil(valores: list[float], p: float) -> float:
    """interpolação linear (P50 = mediana)."""
    v = sorted(valores)
    k = (len(v) - 1) * p / 100
    i = int(k)
    return v[i] if i + 1 >= len(v) else v[i] + (v[i + 1] - v[i]) * (k - i)


def sem_fora_da_curva(valores: list[float]) -> list[float]:
    """tira anúncio com preço absurdo (menos da metade ou mais do dobro da mediana: peça, outro carro, erro)."""
    if len(valores) < 3:
        return valores
    m = percentil(valores, 50)
    return [v for v in valores if m / 2 <= v <= m * 2]


def desconto_do_perfil(perfil: str, premissas: dict) -> float:
    """quanto o carro de leilão vale menos que o comum, pelo estado (em fração: 0.20)."""
    t = (perfil or '').lower()
    for pedaco, campo in _PERFIS:
        if pedaco in t:
            return premissas[campo] / 100
    return premissas['desconto_limpo'] / 100


def _exposicao(exposicao: str) -> str:
    e = (exposicao or '').lower()
    return 'alta' if e.startswith('alt') else 'media' if e.startswith(('méd', 'med')) else ''


def ajuste_chineses(exposicao: str, caindo: bool, premissas: dict) -> float:
    """a mais no desconto quando o modelo sofre concorrência dos chineses e quando o preço já está caindo."""
    e = _exposicao(exposicao)
    a = premissas['chineses_alta'] if e == 'alta' else premissas['chineses_media'] if e == 'media' else 0
    return (a + (premissas['preco_caindo'] if caindo else 0)) / 100


def _explica_desconto(perfil_pct: float, exposicao: str, caindo: bool, premissas: dict) -> str:
    partes = [f'{perfil_pct * 100:.0f}% pelo estado']
    e = _exposicao(exposicao)
    if e:
        partes.append(f'+{premissas["chineses_" + e]:.0f}% concorrência dos chineses')
    if caindo:
        partes.append(f'+{premissas["preco_caindo"]:.0f}% preço já caindo')
    return ', '.join(partes)


def anuncios_limpos(anuncios) -> list[dict]:
    out = []
    for a in anuncios if isinstance(anuncios, list) else []:
        if not isinstance(a, dict):
            continue
        preco = numero(a.get('preco'))
        if preco is None:
            continue
        link = str(a.get('link') or '')
        out.append(
            {
                'titulo': str(a.get('titulo') or '')[:200],
                'preco': preco,
                'km': numero(a.get('km')),
                'local': str(a.get('local') or ''),
                'link': link if link.startswith('http') else None,
                'de_leilao': a.get('de_leilao') is True,
            }
        )
    return out


def _desconto_por_pares(pares, por_link: dict[str, float]) -> float | None:
    """mediana de (1 − leilão ÷ comum) dos pares em que os dois anúncios têm preço."""
    difs = []
    for par in pares if isinstance(pares, list) else []:
        if not isinstance(par, dict):
            continue
        c, lei = por_link.get(str(par.get('comum'))), por_link.get(str(par.get('leilao')))
        if c and lei and lei < c:
            difs.append(1 - lei / c)
    return percentil(difs, 50) if difs else None


def base_de_preco(
    *, anuncios, pares, perfil: str, exposicao: str, caindo: bool, premissas: dict, painel: dict | None = None
) -> dict | None:
    """os preços de carro DE LEILÃO que viram as faixas, do jeito mais confiável que der:
    1) anúncios de leilão (mínimo das premissas), 2) pares comum × leilão, 3) comum − desconto do perfil.
    Sem anúncio da IA (relatório antigo), usa as medianas que o painel já levantou."""
    lista = anuncios_limpos(anuncios)
    leilao = sem_fora_da_curva([a['preco'] for a in lista if a['de_leilao']])
    comum = sem_fora_da_curva([a['preco'] for a in lista if not a['de_leilao']])
    perfil_pct = desconto_do_perfil(perfil, premissas)
    total = perfil_pct + ajuste_chineses(exposicao, caindo, premissas)
    explica = _explica_desconto(perfil_pct, exposicao, caindo, premissas)

    def base(etiqueta, explicacao, precos, desconto, lista_):
        return {
            'etiqueta': etiqueta,
            'explicacao': explicacao,
            'precos': precos,
            'desconto': desconto,
            'anuncios': lista_,
        }

    if leilao and len(leilao) >= premissas['min_anuncios_leilao']:
        return base(
            'Medido', f'{len(leilao)} anúncios de veículo de leilão deste modelo.', leilao, None, lista
        )
    d = _desconto_por_pares(pares, {a['link']: a['preco'] for a in lista if a['link']})
    if d is not None and comum:
        return base(
            'Medido por pares',
            f'Veículo de leilão anunciado {d * 100:.0f}% abaixo do mesmo comum (pares que a IA achou).',
            [p * (1 - d) for p in comum],
            d,
            lista,
        )
    if comum:
        return base(
            'Estimado',
            f'Poucos anúncios de leilão: preço do comum − {total * 100:.0f}% ({explica}).',
            [p * (1 - total) for p in comum],
            total,
            lista,
        )
    painel = painel or {}
    m_lei = numero((painel.get('leilao') or {}).get('mediana'))
    m_com = numero((painel.get('comum') or {}).get('mediana'))
    if m_lei:
        return base(
            'Medido', 'Preço do meio dos anúncios de leilão que o painel levantou.', [m_lei], None, []
        )
    if m_com:
        return base(
            'Estimado',
            f'Preço do meio do comum que o painel levantou − {total * 100:.0f}% ({explica}).',
            [m_com * (1 - total)],
            total,
            [],
        )
    return None


def faixas_de_revenda(
    *, precos: list[float], premissas: dict, comissao_pct: float, taxa: float, lance_atual, lance_max
) -> list[dict]:
    """as 4 faixas: revenda, sobra no lance atual e no máximo, e o lance para empatar. Conserto não entra.
    Total pago = lance + comissão + taxa (nunca frete, transferência nem conserto)."""

    def sobra(revenda, lance):
        return None if lance is None else round(revenda - (lance * (1 + comissao_pct / 100) + taxa), 2)

    out, apertada = [], None
    for chave, nome, como, prazo, pct, neg in FAIXAS:
        revenda = percentil(precos, pct) * (1 - premissas[neg] / 100)
        if chave == 'apertada':
            apertada = revenda
        if chave == 'no_limite' and apertada is not None and revenda >= apertada:
            # anúncios com preço parecido (06/12, C3 2015): a mediana − 15% passava do "vender logo" e as
            # duas empatavam (e as faixas de lance ótimo e bom também). O repasse fica abaixo do "vender
            # logo" pela diferença de negociação das premissas (15% − 8% = 7%).
            revenda = apertada * (1 - max(premissas[neg] - premissas['neg_apertada'], 1) / 100)
        revenda = float(round(revenda, -2))  # anúncio não tem centavo: arredonda para a centena
        out.append(
            {
                'chave': chave,
                'nome': nome,
                'como': como,
                'prazo': prazo,
                'revenda': revenda,
                'sobra_atual': sobra(revenda, lance_atual),
                'sobra_max': sobra(revenda, lance_max),
                'empata': max(0.0, round((revenda - taxa) / (1 + comissao_pct / 100), 2)),
            }
        )
    return out


def so_otima_sobra(faixas: list[dict], *, usar_atual: bool) -> bool:
    """alerta do protótipo: só sobra dinheiro vendendo na ótima (sem pressa). As outras empatam ou perdem."""
    chave = 'sobra_atual' if usar_atual else 'sobra_max'
    sobras = [f[chave] for f in faixas]
    if any(s is None for s in sobras):
        return False
    return sobras[0] > 0 and all(s <= 0 for s in sobras[1:])


# ── calculadora ao vivo (protótipo aprovado em 06/12: design/prototipo-calculadora-ao-vivo.html) ──
# Faixas de LANCE, cada uma garantindo o lucro mínimo das premissas:
#   ótimo = dá lucro até no repasse (no limite) · bom = vendendo logo (apertada)
#   apertado = só com calma (ótima) · ultrapassou = nem com calma sobra o mínimo

ZONAS = {
    'otimo': 'dá lucro até no repasse para lojista',
    'bom': 'dá lucro vendendo logo',
    'apertado': 'só dá lucro vendendo com calma',
    'ultrapassou': 'nem vendendo com calma sobra o lucro mínimo',
}


def _revenda_de(faixas: list[dict], chave: str) -> float:
    return next(f['revenda'] for f in faixas if f['chave'] == chave)


def corte(revenda: float, lucro_pct: float, comissao_pct: float, taxa: float) -> float:
    """maior lance em que (lance + comissão + taxa) ainda deixa o lucro mínimo. Arredonda para baixo."""
    v = (revenda * (1 - lucro_pct / 100) - taxa) / (1 + comissao_pct / 100)
    return max(0.0, float(int(v)))


def cortes_de_lance(faixas: list[dict], *, lucro_pct: float, comissao_pct: float, taxa: float) -> dict:
    return {
        'otimo': corte(_revenda_de(faixas, 'no_limite'), lucro_pct, comissao_pct, taxa),
        'bom': corte(_revenda_de(faixas, 'apertada'), lucro_pct, comissao_pct, taxa),
        'apertado': corte(_revenda_de(faixas, 'otima'), lucro_pct, comissao_pct, taxa),
    }


def zona(lance: float, cortes: dict) -> str:
    if lance <= cortes['otimo']:
        return 'otimo'
    if lance <= cortes['bom']:
        return 'bom'
    if lance <= cortes['apertado']:
        return 'apertado'
    return 'ultrapassou'


def simular(lance: float, faixas: list[dict], cortes: dict, *, comissao_pct: float, taxa: float) -> dict:
    """se comprar neste lance: quanto pagaria e quanto sobra em cada jeito de vender (do mais rápido ao mais lento)."""
    total = round(lance * (1 + comissao_pct / 100) + taxa, 2)
    vendas = []
    for f in reversed(faixas):
        sobra = round(f['revenda'] - total, 2)
        vendas.append(
            {
                'chave': f['chave'],
                'como': f['como'],
                'prazo': f['prazo'],
                'revenda': f['revenda'],
                'sobra': sobra,
                'sobra_pct': round(sobra / f['revenda'] * 100, 1) if f['revenda'] else 0.0,
            }
        )
    z = zona(lance, cortes)
    comissao = round(lance * comissao_pct / 100, 2)
    return {
        'lance': lance,
        'comissao': comissao,
        'taxa': taxa,
        'total': total,
        'zona': z,
        'zona_texto': ZONAS[z],
        'vendas': vendas,
    }


def pecas_sem_pesquisa(p: dict) -> bool:
    """a IA deixou o conserto em branco: sem peças e sem dizer "Sem dano visível" (o pedido obriga um dos dois).
    Só vale para o pedido com "busca" (a partir de 06/12); análises antigas não são cobradas."""
    if 'pecas' not in p or p.get('pecas'):
        return False
    texto = str(p.get('custo_reparo_estimado') or '').strip().lower()
    return not texto.startswith('sem dano')


def preco_da_peca(anuncios: list[dict], limite: int = 10) -> dict | None:
    """os primeiros anúncios da busca do Mercado Livre (a ordem do site é a de relevância): menor e maior preço
    sem os absurdos (menos de 1/3 ou mais de 3x a mediana: acessório, kit, outra peça) e o link do mais barato."""
    validos = [
        a for a in anuncios[:limite] if isinstance(a, dict) and numero(a.get('preco')) and a.get('link')
    ]
    if not validos:
        return None
    meio = percentil([numero(a['preco']) for a in validos], 50)
    bons = [a for a in validos if meio / 3 <= numero(a['preco']) <= meio * 3] or validos
    bons.sort(key=lambda a: numero(a['preco']))
    return {
        'preco_min': round(numero(bons[0]['preco']), 2),
        'preco_max': round(numero(bons[-1]['preco']), 2),
        'link': str(bons[0]['link']),
        'anuncios_ml': len(bons),
    }


# blocos do relatório em que dá para perguntar (as chaves vêm da tela; o nome vai para a IA)
BLOCOS = {
    'margem': 'Até quanto dar de lance',
    'parecer': 'Parecer sobre o lote',
    'origem': 'Origem, documento e edital',
    'mercado': 'Mercado de revenda',
    'fortes': 'Pontos fortes',
    'pecas': 'Peças e conserto',
    'riscos': 'Riscos e problemas conhecidos',
    'fotos': 'O que a IA viu nas fotos',
    'visita': 'Na visita ao pátio',
    'fontes': 'Fontes que a IA consultou',
}


def quer_pesquisar(texto: str) -> bool:
    """a conversa só pesquisa na internet quando a pessoa pede (mais lenta e gasta mais)."""
    t = texto.lower()
    return any(p in t for p in ('pesquis', 'procura', 'busca de novo', 'busque', 'olha na internet'))
