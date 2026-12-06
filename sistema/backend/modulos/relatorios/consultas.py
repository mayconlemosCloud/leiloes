from dataclasses import asdict
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.utils import timezone

from modulos.configuracoes import api as configuracoes
from modulos.leiloes import api as leiloes
from modulos.precos import api as precos
from nucleo.erros import ErroDeNegocio
from nucleo.saida import para_json

from . import dominio
from .esquemas import AndamentoRelatorio
from .models import Acesso, Relatorio

MAX_LOTES = 300


FILA_PARADA = timedelta(seconds=45)  # pedido sem ninguém pegar, com vaga livre: a fila da IA está desligada
IA_CALADA = timedelta(minutes=8)  # gerando sem nenhuma notícia da IA: ela pode ter parado


def _minutos(delta: timedelta) -> str:
    m = int(delta.total_seconds() // 60)
    return 'menos de 1 min' if m < 1 else f'{m} min'


def _agora_na_fila(rel: Relatorio) -> tuple[str, bool]:
    """Na fila a IA ainda não fez nada: diz a verdade sobre a espera (quantos na frente, ou fila parada)."""
    pedido = rel.pedido_em or rel.criado_em
    hora = f'{timezone.localtime(pedido):%H:%M}'
    gerando = Relatorio.objects.filter(estado=Relatorio.Estado.GERANDO).count()
    na_frente = (
        Relatorio.objects.filter(estado=Relatorio.Estado.NA_FILA, pedido_em__lt=pedido)
        .exclude(pk=rel.pk)
        .count()
    )
    vagas = settings.IA_TRABALHADORES
    if gerando >= vagas or na_frente:
        frente = gerando + na_frente
        return (
            f'Pedido às {hora}. {frente} análise{"s" if frente > 1 else ""} na frente: '
            'começa assim que uma vaga abrir.'
        ), False
    esperando = timezone.now() - pedido
    if esperando > FILA_PARADA:
        return (
            f'Pedido às {hora} e ninguém pegou em {_minutos(esperando)}: a fila da IA parece desligada. '
            'Ligue o sistema de novo ("Ligar sistema novo") e ele começa sozinho.'
        ), True
    return f'Pedido às {hora}. Chamando a IA…', False


def andamento(rel: Relatorio) -> dict[str, Any]:
    agora, travado = rel.agora, False
    if rel.estado == Relatorio.Estado.NA_FILA:
        agora, travado = _agora_na_fila(rel)
    elif rel.estado == Relatorio.Estado.GERANDO and timezone.now() - rel.atualizado_em > IA_CALADA:
        travado = True
        agora = (
            f'Sem notícia da IA há {_minutos(timezone.now() - rel.atualizado_em)} (última: {rel.agora}). '
            'Ela pode ter parado; se o sistema foi desligado no meio, peça de novo.'
        )
    return {
        'lote_id': rel.lote_id,
        'estado': rel.estado,
        'passo': rel.passo,
        'total': rel.total,
        'agora': agora,
        'travado': travado,
        'versao': rel.versao,
        'ia': rel.ia,
        'etapas': rel.etapas or [],
        'pedido_em': rel.pedido_em or rel.criado_em,
        'comecou_em': rel.comecou_em,
    }


def andamento_json(rel: Relatorio) -> dict[str, Any]:
    return para_json(AndamentoRelatorio.model_validate(andamento(rel)))


def status_dos_lotes(*, pessoa: Any, lote_ids: list[int]) -> list[dict[str, Any]]:
    """Quem não pediu vê "sem relatório", mesmo que outra pessoa tenha pedido: o interesse dos
    outros num lote não vaza."""
    if len(lote_ids) > MAX_LOTES:
        raise ErroDeNegocio('muitos_lotes', f'Peça no máximo {MAX_LOTES} lotes por vez.')
    meus: dict[int, Relatorio] = {}
    if pessoa is not None and pessoa.is_authenticated:
        acessos = Acesso.objects.select_related('relatorio').filter(
            pessoa=pessoa, relatorio__lote_id__in=lote_ids
        )
        meus = {a.relatorio.lote_id: a.relatorio for a in acessos}
    vazio = {
        'estado': 'sem_relatorio',
        'passo': 0,
        'total': 0,
        'agora': '',
        'travado': False,
        'versao': 0,
        'ia': '',
        'etapas': [],
        'pedido_em': None,
        'comecou_em': None,
        'meu': False,
    }
    return [andamento(meus[i]) | {'meu': True} if i in meus else {'lote_id': i} | vazio for i in lote_ids]


def pergunta_json(p) -> dict[str, Any]:
    return {
        'id': p.pk,
        'bloco': p.bloco,
        'texto': p.texto,
        'estado': p.estado,
        'agora': p.agora,
        'resposta': p.resposta,
        'base': p.base,
        'corrigir': p.corrigir,
        'ia': p.ia,
        'criado_em': p.criado_em,
    }


def conversa(*, pessoa: Any, lote_id: int) -> list[dict[str, Any]]:
    """as perguntas desta pessoa sobre a análise do lote, da mais velha para a mais nova."""
    from .models import Pergunta

    return [pergunta_json(p) for p in Pergunta.objects.filter(pessoa=pessoa, relatorio__lote_id=lote_id)]


def relatorio_completo(*, pessoa: Any, lote_id: int) -> dict[str, Any]:
    acesso = (
        Acesso.objects.select_related('relatorio').filter(pessoa=pessoa, relatorio__lote_id=lote_id).first()
    )
    if acesso is None or acesso.relatorio.estado != Relatorio.Estado.PRONTO:
        raise ErroDeNegocio('relatorio_indisponivel', 'Este relatório ainda não está com você.', 404)
    margem = precos.margem_do_lote(lote_id)
    conteudo = acesso.relatorio.conteudo or {}
    return {
        'lote_id': lote_id,
        'achados': conteudo.get('achados', []),
        'parecer': _parecer(conteudo),
        'margem': asdict(margem) if margem else None,
        'revenda': revenda(lote_id, conteudo.get('parecer')),
    }


def _dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def _f(v) -> float | None:
    return None if v is None else float(v)


def revenda(lote_id: int, parecer, lance: float | None = None) -> dict | None:
    """as 4 faixas, calculadas na hora com as premissas de agora (mudou a premissa, muda a conta)."""
    lote = leiloes.lote_resumo(lote_id)
    if lote is None:
        return None
    p = _dict(parecer)
    mercado, analise = _dict(p.get('mercado')), _dict(p.get('analise'))
    premissas = configuracoes.premissas_revenda()
    base = dominio.base_de_preco(
        anuncios=mercado.get('anuncios'),
        pares=mercado.get('pares'),
        perfil=str(analise.get('perfil_desconto') or ''),
        exposicao=str(analise.get('exposicao_chineses') or ''),
        caindo=str(mercado.get('tendencia_preco') or '').lower().startswith('cain'),
        premissas=premissas,
        painel=precos.mercado_do_lote(lote_id),
    )
    if base is None:
        return None
    comissao, taxa = float(lote.comissao_pct), float(lote.taxa)
    atual, maximo = _f(lote.lance_inicial), _f(lote.lance_maximo)
    faixas = dominio.faixas_de_revenda(
        precos=base['precos'],
        premissas=premissas,
        comissao_pct=comissao,
        taxa=taxa,
        lance_atual=atual,
        lance_max=maximo,
    )
    esperada = _dict(p.get('faixa_esperada'))
    faixa_ia = str(esperada.get('faixa') or '').replace('-', '_')
    cortes = dominio.cortes_de_lance(
        faixas, lucro_pct=premissas['lucro_minimo'], comissao_pct=comissao, taxa=taxa
    )
    painel = precos.mercado_do_lote(lote_id)
    comum = _mercado_de(base['anuncios'], False, painel.get('comum'))
    leilao = _mercado_de(base['anuncios'], True, painel.get('leilao'))
    bruto = dominio.percentil(base['precos'], 50)
    alvo = float(round(bruto, -2))
    if lance is None:
        lance = atual
    return {
        'cortes': cortes,
        'lucro_minimo_pct': premissas['lucro_minimo'],
        'comum': comum,
        'leilao': leilao,
        'preco_alvo': alvo,
        'vantagem': float(round(comum['mediana'] - bruto, -2)) if comum else None,
        'vantagem_pct': round((1 - bruto / comum['mediana']) * 100, 1) if comum else None,
        'simulacao': None
        if lance is None
        else dominio.simular(lance, faixas, cortes, comissao_pct=comissao, taxa=taxa),
        'etiqueta': base['etiqueta'],
        'explicacao': base['explicacao'],
        'desconto': base['desconto'],
        'lance_atual': atual,
        'lance_max': maximo,
        'total_atual': None if atual is None else round(atual * (1 + comissao / 100) + taxa, 2),
        'total_max': None if maximo is None else round(maximo * (1 + comissao / 100) + taxa, 2),
        'comissao_pct': comissao,
        'taxa': taxa,
        'faixas': faixas,
        'faixa_ia': faixa_ia if faixa_ia in {f['chave'] for f in faixas} else None,
        'faixa_ia_por_que': str(esperada.get('por_que') or ''),
        'conserto': _conserto(p),
        'anuncios': base['anuncios'],
        'so_otima_sobra': dominio.so_otima_sobra(faixas, usar_atual=atual is not None),
    }


def _mercado_de(anuncios: list[dict], de_leilao: bool, painel: dict | None) -> dict | None:
    """preço do meio de um grupo de anúncios (os da IA; sem eles, o que o painel levantou na OLX)."""
    precos_ = dominio.sem_fora_da_curva([a['preco'] for a in anuncios if a['de_leilao'] == de_leilao])
    if precos_:
        return {
            'mediana': float(round(dominio.percentil(precos_, 50))),
            'minimo': float(min(precos_)),
            'maximo': float(max(precos_)),
            'anuncios': len(precos_),
            'link': None,
        }
    m = dominio.numero((painel or {}).get('mediana'))
    if m:
        return {
            'mediana': m,
            'anuncios': int((painel or {}).get('anuncios') or 0),
            'link': (painel or {}).get('link'),
        }
    return None


def revenda_do_lote(*, pessoa: Any, lote_id: int, lance: float | None = None) -> dict:
    """calculadora ao vivo: vale para qualquer lote, sem análise completa. Se a pessoa tem o relatório
    pronto, usa os anúncios que a IA trouxe (mais precisos); senão, o preço da OLX que o painel levantou."""
    parecer = None
    if getattr(pessoa, 'is_authenticated', False):
        acesso = (
            Acesso.objects.select_related('relatorio')
            .filter(pessoa=pessoa, relatorio__lote_id=lote_id, relatorio__estado=Relatorio.Estado.PRONTO)
            .first()
        )
        if acesso:
            parecer = (acesso.relatorio.conteudo or {}).get('parecer')
    return {'lote_id': lote_id, 'revenda': revenda(lote_id, parecer, lance)}


def _conserto(p: dict) -> dict | None:
    """peças confirmadas somadas + o texto da IA. Fica fora da conta das faixas."""
    pecas = [x for x in _lista(p.get('pecas')) if isinstance(x, dict) and x.get('confirmado') is not False]
    pmin = [dominio.numero(x.get('preco_min')) for x in pecas]
    pmax = [dominio.numero(x.get('preco_max') or x.get('preco_min')) for x in pecas]
    c = {
        'pecas_min': sum(v for v in pmin if v) or None,
        'pecas_max': sum(v for v in pmax if v) or None,
        'texto': str(p.get('custo_reparo_estimado') or ''),
    }
    return c if c['pecas_min'] or c['texto'] else None


def _lista(v) -> list:
    return v if isinstance(v, list) else []


def _parecer(conteudo: dict) -> dict | None:
    """o parecer da IA limpo para a tela (a IA às vezes manda texto onde era objeto)."""
    p = conteudo.get('parecer')
    if not isinstance(p, dict):
        return None

    def com_link(x):
        if isinstance(x, dict):
            return {
                'titulo': str(x.get('titulo') or x.get('texto') or ''),
                'explicacao': str(x.get('explicacao') or ''),
                'custo': x.get('custo') and str(x['custo']),
                'fonte': x.get('fonte') and str(x['fonte']),
            }
        return {'titulo': str(x)}

    def numero(v):
        try:
            return float(v) if v not in (None, '') else None
        except (TypeError, ValueError):
            return None

    return {
        'veredito': str(p.get('veredito') or ''),
        **_nota(p.get('nota')),
        'resumo': str(p.get('resumo') or ''),
        'fatos': _fatos(p),
        'pontos_fortes': [com_link(x) for x in _lista(p.get('pontos_fortes'))],
        'mercado': _mercado(p.get('mercado')),
        'historico': str(p.get('historico') or ''),
        'ate_onde_ir': str(p.get('ate_onde_ir') or ''),
        'riscos': [com_link(x) for x in _lista(p.get('riscos'))],
        'problemas_do_modelo': [com_link(x) for x in _lista(p.get('problemas_do_modelo'))],
        'pecas': [
            {
                'peca': str(x.get('peca')),
                'confirmado': x.get('confirmado') is not False,
                'preco_min': numero(x.get('preco_min')),
                'preco_max': numero(x.get('preco_max')),
                'link': x.get('link') and str(x['link']),
                'obs': str(x.get('obs') or ''),
            }
            for x in _lista(p.get('pecas'))
            if isinstance(x, dict) and x.get('peca')
        ],
        'custo_reparo_estimado': str(p.get('custo_reparo_estimado') or ''),
        'na_visita': [str(x) for x in _lista(p.get('na_visita'))],
        'nao_deu_para_ver': [str(x) for x in _lista(p.get('nao_deu_para_ver'))],
        'fotos_vistas': [
            {'foto': str(x.get('foto') or ''), 'o_que_vi': str(x.get('o_que_vi') or '')}
            for x in _lista(p.get('fotos_vistas'))
            if isinstance(x, dict)
        ],
        'fontes': [str(x) for x in _lista(p.get('fontes')) if str(x).startswith('http')],
        'fonte_ia': str(conteudo.get('fonte') or ''),
    }


def _nota(n) -> dict:
    """pedido v1: nota é número; v2: {"valor": 7, "descontos": ["-2: ..."]}."""
    if isinstance(n, dict):
        valor, descontos = n.get('valor'), [str(x) for x in _lista(n.get('descontos'))]
    else:
        valor, descontos = n, []
    try:
        valor = float(valor) if valor not in (None, '') else None
    except (TypeError, ValueError):
        valor = None
    return {'nota': valor, 'nota_descontos': descontos}


def _mercado(m) -> dict | None:
    if not isinstance(m, dict):
        return None
    campos = ('onde_procurou', 'data_pesquisa', 'lacunas', 'revende', 'seguro', 'tendencia_preco')
    return {c: str(m.get(c) or '') for c in campos}


def _sim_nao(v) -> str:
    return 'sim' if v is True else 'não' if v is False else 'não se sabe'


def _fatos(p: dict) -> list[dict]:
    """origem, documento, estado e edital do pedido v2, em frases curtas."""
    out = []

    def fato(grupo, texto, base='', certeza=''):
        if texto:
            out.append(
                {'grupo': grupo, 'texto': str(texto), 'base': str(base or ''), 'certeza': str(certeza or '')}
            )

    o = _dict(p.get('origem'))
    if o:
        tipos = {
            'financeira': 'financeira/banco',
            'seguradora': 'seguradora',
            'patio': 'pátio/Detran',
            'frota': 'frota',
        }
        tipo = tipos.get(str(o.get('tipo') or ''), o.get('tipo'))
        monta = f', {o["monta"]} monta' if o.get('monta') else ''
        fato('Origem', tipo and f'Veio de {tipo}{monta}.', o.get('trecho') or o.get('base'), o.get('certeza'))
        for a in _lista(o.get('alertas')):
            fato('Origem', a, o.get('base'), o.get('certeza'))
    d = _dict(p.get('documento'))
    if d:
        fato('Documento', f'Vem com documento: {_sim_nao(d.get("tem_documento"))}.', 'edital')
        if d.get('debitos_quem_paga'):
            fato(
                'Documento',
                f'Débitos (IPVA, multas): paga o {d["debitos_quem_paga"]}.',
                d.get('trecho_edital'),
            )
    e = _dict(p.get('estado'))
    if e:
        km = e.get('km')
        km = (
            f' · km {km:,.0f}'.replace(',', '.')
            if isinstance(km, (int, float)) and not isinstance(km, bool)
            else ''
        )
        fato(
            'Estado',
            f'Chave: {_sim_nao(e.get("chave"))} · liga: {_sim_nao(e.get("liga"))}{km}',
            e.get('base'),
        )
    ed = _dict(p.get('edital'))
    for chave, rotulo in (
        ('prazo_pagamento', 'Pagar em'),
        ('retirada', 'Retirada'),
        ('multa_desistencia', 'Multa se desistir'),
    ):
        if ed.get(chave):
            fato('Edital', f'{rotulo}: {ed[chave]}', 'edital')
    for x in _lista(ed.get('outros')):
        fato('Edital', x, 'edital')
    return out
