from dataclasses import asdict
from typing import Any

from modulos.precos import api as precos
from nucleo.erros import ErroDeNegocio
from nucleo.saida import para_json

from .esquemas import AndamentoRelatorio
from .models import Acesso, Relatorio

MAX_LOTES = 300


def andamento(rel: Relatorio) -> dict[str, Any]:
    return {
        'lote_id': rel.lote_id,
        'estado': rel.estado,
        'passo': rel.passo,
        'total': rel.total,
        'agora': rel.agora,
        'versao': rel.versao,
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
    vazio = {'estado': 'sem_relatorio', 'passo': 0, 'total': 0, 'agora': '', 'versao': 0, 'meu': False}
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
