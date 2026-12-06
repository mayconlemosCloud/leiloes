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
    if p.get('nao_deu_para_ver'):
        out.append(item('aviso', 'Não deu para ver', ' · '.join(map(str, p['nao_deu_para_ver']))))
    if p.get('na_visita'):
        out.append(item('aviso', 'Na visita, confira', ' · '.join(map(str, p['na_visita']))))
    for f in p.get('fotos_vistas') or []:
        if isinstance(f, dict) and f.get('o_que_vi'):
            out.append(item('aviso', f'Foto {f.get("foto", "")}', f['o_que_vi']))
    return out
