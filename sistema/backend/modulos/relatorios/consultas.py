from dataclasses import asdict
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.utils import timezone

from modulos.precos import api as precos
from nucleo.erros import ErroDeNegocio
from nucleo.saida import para_json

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


def relatorio_completo(*, pessoa: Any, lote_id: int) -> dict[str, Any]:
    acesso = (
        Acesso.objects.select_related('relatorio').filter(pessoa=pessoa, relatorio__lote_id=lote_id).first()
    )
    if acesso is None or acesso.relatorio.estado != Relatorio.Estado.PRONTO:
        raise ErroDeNegocio('relatorio_indisponivel', 'Este relatório ainda não está com você.', 404)
    margem = precos.margem_do_lote(lote_id)
    return {
        'lote_id': lote_id,
        'achados': (acesso.relatorio.conteudo or {}).get('achados', []),
        'parecer': _parecer(acesso.relatorio.conteudo or {}),
        'margem': asdict(margem) if margem else None,
    }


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
        'resumo': str(p.get('resumo') or ''),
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
