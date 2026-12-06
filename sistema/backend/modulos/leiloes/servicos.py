"""Escritas (regras de uso)."""

import re
from typing import Any

from django.db import models, transaction

from nucleo.erros import ErroDeNegocio

from .models import Favorito, Leilao, Leiloeiro, Lote


@transaction.atomic
def favorito_alternar(*, pessoa: Any, lote_id: int) -> bool:
    """Marca ou desmarca. Devolve se ficou favorito."""
    lote = Lote.objects.filter(pk=lote_id).first()
    if lote is None:
        raise ErroDeNegocio('lote_inexistente', 'Lote não encontrado.', 404)
    favorito, criado = Favorito.objects.get_or_create(pessoa=pessoa, lote=lote)
    if not criado:
        favorito.delete()
    return criado


def _site():
    from django.conf import settings
    from django.utils.module_loading import import_string

    return import_string(settings.SITES_LEILOEIROS)()


def _banco():
    from django.conf import settings
    from django.utils.module_loading import import_string

    return import_string(settings.BANCO_ANTERIOR)()


def _leiloeiro(slug: str, nome: str) -> Leiloeiro:
    return Leiloeiro.objects.get_or_create(slug=slug, defaults={'nome': nome})[0]


NOMES = {'freitas': 'Freitas Leiloeiro', 'vip': 'VIP Leilões', 'sodre': 'Sodré Santoro'}


def _codigo_livre(leiloeiro: Leiloeiro, base: str) -> str:
    codigo, n = base[:40], 1
    while Leilao.objects.filter(leiloeiro=leiloeiro, codigo=codigo).exists():
        n += 1
        codigo = f'{base[:36]}-{n}'
    return codigo


def leilao_salvar(*, leilao_id: int | None = None, dados: dict[str, Any]) -> int:
    """Cadastro com o nome e os dois links. O link do leilão diz de quem é (Freitas, VIP ou Sodré);
    o resto vem depois, na fila: do banco do painel atual se ele já tiver o leilão, senão do site."""
    from .tarefas import importar_leilao

    link_site = (dados.get('link_site') or '').strip()
    link_live = (dados.get('link_live') or '').strip()
    nome = (dados.get('nome') or '').strip()
    achado = _site().reconhecer(link_site) if link_site else None
    if link_site and not achado:
        raise ErroDeNegocio(
            'link_desconhecido', 'Não reconheci esse link. Use o link do leilão da Freitas, VIP ou Sodré.'
        )
    with transaction.atomic():
        if leilao_id:
            leilao = Leilao.objects.filter(pk=leilao_id).first()
            if leilao is None:
                raise ErroDeNegocio('leilao_inexistente', 'Leilão não encontrado.', 404)
        else:
            if not achado:
                raise ErroDeNegocio('sem_link', 'Cole o link do leilão no site do leiloeiro.')
            ja = Leilao.objects.filter(leiloeiro__slug=achado.leiloeiro, codigo=achado.codigo).first()
            if ja:
                return ja.id
            leilao = Leilao(
                leiloeiro=_leiloeiro(achado.leiloeiro, achado.leiloeiro_nome),
                codigo=achado.codigo,
                comissao_pct=achado.comissao_pct,
                taxa_padrao=achado.taxa_padrao or 0,
            )
        leilao.nome = nome or leilao.nome or (achado.nome if achado else '')
        leilao.link_live = link_live or leilao.link_live
        leilao.link_site = link_site or leilao.link_site
        leilao.importando = True
        leilao.importacao = 'Na fila para buscar os lotes…'
        leilao.save()
        transaction.on_commit(lambda: importar_leilao.enqueue(leilao_id=leilao.id))
    return leilao.id


def leilao_do_painel(*, painel_id: int) -> int:
    """Traz um leilão que já está no banco do painel atual (serve para os que já passaram, sem link)."""
    from .tarefas import importar_leilao

    g = _banco().buscar(painel_id)
    if g is None:
        raise ErroDeNegocio('nao_achei', 'Esse leilão não está no banco do painel.', 404)
    ja = Leilao.objects.filter(painel_id=painel_id).first()
    if ja:
        return ja.id
    leiloeiro = _leiloeiro(g.leiloeiro, NOMES.get(g.leiloeiro, g.leiloeiro.title()))
    with transaction.atomic():
        leilao = Leilao.objects.create(
            leiloeiro=leiloeiro,
            codigo=_codigo_livre(leiloeiro, g.codigo),
            nome=g.nome,
            link_live=f'https://www.youtube.com/watch?v={g.video}' if g.video else '',
            painel_id=g.id,
            inicio=_data(g.data),
            comissao_pct=5,
            taxa_padrao=1900 if g.leiloeiro == 'vip' else 0,
            importando=True,
            importacao='Na fila para trazer os lotes do painel…',
        )
        transaction.on_commit(lambda: importar_leilao.enqueue(leilao_id=leilao.id))
    return leilao.id


def _data(texto: str | None):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    try:
        return (
            datetime.fromisoformat(texto).replace(hour=10, tzinfo=ZoneInfo('America/Sao_Paulo'))
            if texto
            else None
        )
    except ValueError:
        return None


def _andamento(leilao_id: int, texto: str, fim: bool = False) -> None:
    Leilao.objects.filter(pk=leilao_id).update(importacao=texto[:300], importando=not fim)


def _gravar_lote(leilao_id: int, lt, sobrescrever_ficha: bool) -> Lote:
    tipo = (
        Lote.Tipo.MOTO
        if re.search(
            r'\b(MOTO|HONDA/(CG|PCX|BIZ|POP|CB|XRE|NXR|ELITE|ADV)|YAMAHA|SHINERAY|SUZUKI/(GSR|BURGMAN))',
            lt.titulo.upper(),
        )
        else Lote.Tipo.CARRO
    )
    campos = {
        'titulo': lt.titulo,
        'tipo': tipo,
        'ano': lt.ano,
        'lance_inicial': lt.lance_inicial,
        'ja_tem_lance': lt.ja_tem_lance,
        'link': lt.link,
    }
    if sobrescrever_ficha:
        campos.update(
            fipe=lt.fipe,
            taxa=lt.taxa,
            descricao=lt.descricao,
            lance_otimo=lt.lance_otimo,
            lance_bom=lt.lance_bom,
            lance_maximo=lt.lance_maximo,
        )
        if lt.lance_maximo is not None:  # a análise que o painel já fez vale: não refaz
            campos.update(
                modelo_fipe=lt.modelo_fipe[:120],
                codigo_fipe='',
                fipe_mes='',
                analise_aviso='',
                analise_estado='pronta',
            )
    lote, _ = Lote.objects.update_or_create(leilao_id=leilao_id, numero=lt.numero, defaults=campos)
    return lote


def fotos_para_analise(lote_id: int, existentes: tuple[str, ...]) -> tuple[str, ...]:
    from .portas import LoteNoSite, NaoDaParaLer

    lote = Lote.objects.select_related('leilao').get(pk=lote_id)
    leilao = lote.leilao
    locais = _banco().fotos_do_lote(leilao.painel_id, lote.numero) if leilao.painel_id else []
    if locais:
        # o painel atual já baixou as MESMAS fotos do site: somar com os links mandava cada foto duas
        # vezes para a IA (30 em vez de 15). Ficam as cópias do painel + as que a equipe subiu aqui.
        enviadas_aqui = [f for f in existentes if not f.startswith('http')]
        return tuple(dict.fromkeys([*locais, *enviadas_aqui]))
    if existentes:
        return tuple(dict.fromkeys(existentes))
    link = leilao.link_site or lote.link
    if not link:
        return ()
    site = _site()
    achado = site.reconhecer(link)
    if not achado:
        return ()
    try:
        return tuple(site.fotos(achado, LoteNoSite(numero=lote.numero, titulo=lote.titulo, link=lote.link)))
    except (NaoDaParaLer, OSError):
        return ()


def _fotos_do_site(leilao_id: int) -> None:
    """Busca no site só as fotos que faltam. Favoritos e lotes com análise completa primeiro."""
    from .models import Foto
    from .portas import LoteNoSite, NaoDaParaLer

    leilao = Leilao.objects.get(pk=leilao_id)
    site = _site()
    achado = site.reconhecer(leilao.link_site) if leilao.link_site else None
    if not achado:
        return
    sem = list(
        Lote.objects.filter(leilao_id=leilao_id, fotos__isnull=True).annotate(n_fav=models.Count('favoritos'))
    )
    sem.sort(key=lambda lt: (lt.n_fav == 0, lt.numero))
    try:
        for i, lote in enumerate(sem, 1):
            _andamento(leilao_id, f'Buscando fotos no site: {i} de {len(sem)} (favoritos primeiro, devagar)')
            urls = site.fotos(achado, LoteNoSite(numero=lote.numero, titulo=lote.titulo, link=lote.link))
            if urls and not lote.fotos.exists():
                Foto.objects.bulk_create(Foto(lote=lote, url=u, ordem=k) for k, u in enumerate(urls))
        _andamento(leilao_id, 'Pronto: lotes, análise, favoritos e fotos.', fim=True)
    except NaoDaParaLer as erro:
        _andamento(leilao_id, f'Fotos: parei, {erro}', fim=True)


def importar(leilao_id: int) -> None:
    """Roda na fila. 1) banco do painel atual, se ele já tem o leilão (rápido, sem tocar no site);
    2) senão o site: lista de lotes (1 consulta) e depois a ficha e as fotos de cada lote, devagar."""
    from .models import Foto
    from .portas import NaoDaParaLer

    leilao = Leilao.objects.select_related('leiloeiro').get(pk=leilao_id)
    banco = _banco()
    guardado = None
    if leilao.painel_id:
        guardado = banco.buscar(leilao.painel_id)
    elif banco.disponivel():
        guardado = banco.achar(leilao.leiloeiro.slug, leilao.codigo)
    if guardado:
        lotes = banco.lotes(guardado.id)
        from django.contrib.auth import get_user_model

        from nucleo.sinais import mercado_do_painel, parecer_do_painel

        equipe = list(get_user_model().objects.filter(is_staff=True))  # o painel atual é da equipe
        for lt in lotes:
            lote = _gravar_lote(leilao_id, lt, sobrescrever_ficha=True)
            if lt.favorito:  # a estrela marcada no painel continua marcada
                for pessoa in equipe:
                    Favorito.objects.get_or_create(pessoa=pessoa, lote=lote)
            if lt.parecer:  # a análise completa que já foi feita no painel não se paga de novo
                parecer_do_painel.send(sender=None, lote_id=lote.id, parecer=lt.parecer, pessoas=equipe)
            if lt.mercado:  # o preço da OLX que o painel já leu
                mercado_do_painel.send(sender=None, lote_id=lote.id, mercado=list(lt.mercado))
        mudou = {'painel_id': guardado.id}
        if not leilao.inicio and guardado.data:
            mudou['inicio'] = _data(guardado.data)
        if not leilao.link_live and guardado.video:
            mudou['link_live'] = f'https://www.youtube.com/watch?v={guardado.video}'
        Leilao.objects.filter(pk=leilao_id).update(**mudou)
        analisar_leilao(leilao_id, so_sem_analise=True)  # só os lotes que o painel não analisou
        _fotos_do_site(leilao_id)  # o painel não guarda fotos: vêm do site, devagar
        return

    site = _site()
    achado = site.reconhecer(leilao.link_site)
    if not achado:
        _andamento(leilao_id, 'Sem link do leilão: não tenho de onde buscar os lotes.', fim=True)
        return
    try:
        _andamento(leilao_id, f'Lendo a lista de lotes no site da {achado.leiloeiro_nome}…')
        lotes = site.lotes(achado)
        if not lotes:
            _andamento(leilao_id, 'O site não mostrou nenhum lote neste leilão.', fim=True)
            return
        for lt in lotes:
            _gravar_lote(leilao_id, lt, sobrescrever_ficha=False)
        for i, lt in enumerate(lotes, 1):
            _andamento(
                leilao_id, f'Lendo fichas e fotos: {i} de {len(lotes)} (devagar, para o site não bloquear)'
            )
            lote = Lote.objects.get(leilao_id=leilao_id, numero=lt.numero)
            if lote.descricao and lote.fotos.exists():
                continue  # já lido numa importação anterior
            ficha = site.ficha(achado, lt)
            Lote.objects.filter(pk=lote.pk).update(
                descricao=ficha.descricao or lote.descricao,
                taxa=ficha.taxa if ficha.taxa is not None else lote.taxa,
            )
            if ficha.fotos and not lote.fotos.exists():
                Foto.objects.bulk_create(Foto(lote=lote, url=u, ordem=k) for k, u in enumerate(ficha.fotos))
        analisar_leilao(leilao_id)
    except NaoDaParaLer as erro:
        _andamento(leilao_id, f'Parei: {erro}', fim=True)


@transaction.atomic
def lotes_salvar(*, leilao_id: int, lotes: list[dict[str, Any]]) -> None:
    """Grava a lista de lotes digitada (o número do lote é a chave). Lote que saiu da lista é apagado."""
    if not Leilao.objects.filter(pk=leilao_id).exists():
        raise ErroDeNegocio('leilao_inexistente', 'Leilão não encontrado.', 404)
    numeros = [lote['numero'] for lote in lotes]
    if len(numeros) != len(set(numeros)):
        raise ErroDeNegocio('lote_repetido', 'Tem número de lote repetido na lista.')
    for lote in lotes:
        if not (lote.get('titulo') or '').strip():
            raise ErroDeNegocio('titulo_vazio', f'O lote {lote["numero"]} está sem nome.')
        tipo = lote.get('tipo') if lote.get('tipo') in Lote.Tipo.values else Lote.Tipo.CARRO
        Lote.objects.update_or_create(
            leilao_id=leilao_id,
            numero=lote['numero'],
            defaults={
                'titulo': lote['titulo'].strip(),
                'tipo': tipo,
                'ano': lote.get('ano'),
                'fipe': lote.get('fipe'),
                'lance_inicial': lote.get('lance_inicial'),
                'taxa': lote.get('taxa'),
                'descricao': (lote.get('descricao') or '').strip(),
                'link': (lote.get('link') or '').strip(),
            },
        )
    Lote.objects.filter(leilao_id=leilao_id).exclude(numero__in=numeros).delete()


FOTO_TIPOS = {'image/jpeg', 'image/png', 'image/webp'}
FOTO_MAX = 8 * 1024 * 1024


@transaction.atomic
def fotos_adicionar(*, lote_id: int, arquivos: list[Any]) -> None:
    from .models import Foto

    lote = Lote.objects.filter(pk=lote_id).first()
    if lote is None:
        raise ErroDeNegocio('lote_inexistente', 'Lote não encontrado.', 404)
    ordem = lote.fotos.count()
    for arq in arquivos:
        if arq.content_type not in FOTO_TIPOS:
            raise ErroDeNegocio('foto_tipo', f'"{arq.name}" não é foto (use JPG, PNG ou WebP).')
        if arq.size > FOTO_MAX:
            raise ErroDeNegocio('foto_grande', f'"{arq.name}" passa de 8 MB.')
        Foto.objects.create(lote=lote, arquivo=arq, ordem=ordem)
        ordem += 1


def foto_apagar(*, foto_id: int) -> None:
    from .models import Foto

    foto = Foto.objects.filter(pk=foto_id).first()
    if foto:
        foto.arquivo.delete(save=False)
        foto.delete()


def _fipe():
    from django.conf import settings
    from django.utils.module_loading import import_string

    return import_string(settings.TABELA_FIPE)()


def analisar_lote(lote_id: int, fipe=None) -> None:
    """Análise grátis, sem IA: acha a versão na FIPE oficial (título + ficha) e calcula ótimo, bom e
    máximo de LANCE. Guarda o código FIPE e o mês para a pessoa conferir no site oficial."""
    from decimal import Decimal

    from . import dominio

    lote = Lote.objects.select_related('leilao').filter(pk=lote_id).first()
    if lote is None:
        return
    fipe = fipe or _fipe()
    try:
        ops = fipe.opcoes(lote.titulo, lote.ano, lote.tipo) if lote.ano else []
        if lote.ano and not ops:  # o site às vezes diz carro para moto (Honda Elite, ADV) e vice-versa
            ops = fipe.opcoes(lote.titulo, lote.ano, 'carro' if lote.tipo == 'moto' else 'moto')
    except ConnectionError as erro:
        Lote.objects.filter(pk=lote_id).update(
            analise_estado='erro', analise_aviso=f'FIPE fora do ar agora: {erro}'[:300]
        )
        return
    v = dominio.escolher(lote.titulo, ops, lote.descricao)
    if v is None:
        Lote.objects.filter(pk=lote_id).update(
            analise_estado='pronta',
            analise_aviso='Não achei este veículo na tabela FIPE: sem estimativa.',
            fipe=None,
            lance_otimo=None,
            lance_bom=None,
            lance_maximo=None,
            modelo_fipe='',
            codigo_fipe='',
            fipe_mes='',
        )
        return
    taxa = float(lote.taxa if lote.taxa is not None else (lote.leilao.taxa_padrao or dominio.TAXA_PADRAO))
    sinistro = bool(
        re.search(r'SINISTR|SUCATA|M[EÉ]DIA MONTA|GRANDE MONTA', f'{lote.titulo} {lote.descricao}'.upper())
    )
    fx = dominio.faixa_fipe(v.valor, sinistro, taxa)
    mes = next((o.get('mes', '') for o in ops if o.get('modelo') == v.modelo), '')
    Lote.objects.filter(pk=lote_id).update(
        fipe=Decimal(str(v.valor)),
        modelo_fipe=v.modelo[:120],
        codigo_fipe=v.codigo,
        fipe_mes=mes,
        lance_otimo=fx['otimo'],
        lance_bom=fx['bom'],
        lance_maximo=fx['maximo'],
        analise_aviso=dominio.aviso(v),
        analise_estado='pronta',
    )


def analisar_leilao(leilao_id: int, so_sem_analise: bool = False) -> None:
    """Roda a análise grátis nos lotes do leilão (depois de importar). Com so_sem_analise, pula os lotes
    que já têm análise (ex.: a que o painel atual fez)."""
    fipe = _fipe()
    qs = Lote.objects.filter(leilao_id=leilao_id)
    if so_sem_analise:
        qs = qs.filter(lance_maximo__isnull=True)
    ids = list(qs.order_by('numero').values_list('id', flat=True))
    if not ids:
        _andamento(leilao_id, 'Pronto: análise do painel atual.', fim=True)
        return
    for i, lote_id in enumerate(ids, 1):
        _andamento(leilao_id, f'Calculando FIPE e até quanto dar de lance: {i} de {len(ids)}')
        analisar_lote(lote_id, fipe)
    _andamento(leilao_id, f'Pronto: {len(ids)} lotes com FIPE e análise.', fim=True)


def pedir_analise(*, lote_id: int) -> None:
    from .tarefas import analisar

    if not Lote.objects.filter(pk=lote_id).update(analise_estado='na_fila'):
        raise ErroDeNegocio('lote_inexistente', 'Lote não encontrado.', 404)
    transaction.on_commit(lambda: analisar.enqueue(lote_id=lote_id))


def versoes_fipe(lote_id: int) -> list[dict]:
    """versões FIPE possíveis do lote (mesma marca e ano), para a IA escolher a certa. Falhou = []."""
    lote = Lote.objects.filter(pk=lote_id).first()
    if lote is None or not lote.ano:
        return []
    fipe = _fipe()
    try:
        ops = fipe.opcoes(lote.titulo, lote.ano, lote.tipo)
        if not ops:
            ops = fipe.opcoes(lote.titulo, lote.ano, 'carro' if lote.tipo == 'moto' else 'moto')
    except ConnectionError:
        return []
    from . import dominio

    return [o for o in ops if dominio.modelo_confere(lote.titulo, o['modelo'])] or ops


def aplicar_versao_da_ia(lote_id: int, modelo: str, perfil: str = '') -> str:
    """A IA viu fotos e ficha e disse qual é a versão: o VALOR vem da FIPE oficial (nunca da IA) e a faixa
    sai da regra. Perfil "sinistro"/"grave" usa o desconto maior. -> aviso ('' se aplicou)."""
    from decimal import Decimal

    from . import dominio

    lote = Lote.objects.select_related('leilao').filter(pk=lote_id).first()
    if lote is None or not modelo:
        return 'a IA não disse a versão FIPE: mantida a anterior'
    o = next((x for x in versoes_fipe(lote_id) if x['modelo'] == modelo), None)
    if o is None:
        return f'a versão "{modelo}" não está na tabela FIPE: mantida a anterior'
    taxa = float(lote.taxa if lote.taxa is not None else (lote.leilao.taxa_padrao or dominio.TAXA_PADRAO))
    texto = f'{lote.titulo} {lote.descricao} {perfil}'.upper()
    sinistro = bool(re.search(r'SINISTR|SUCATA|M[EÉ]DIA MONTA|GRANDE MONTA|ESTRUTURAL|GRAVE', texto))
    fx = dominio.faixa_fipe(o['valor'], sinistro, taxa)
    Lote.objects.filter(pk=lote_id).update(
        fipe=Decimal(str(o['valor'])),
        modelo_fipe=o['modelo'][:120],
        codigo_fipe=o.get('codigo', ''),
        fipe_mes=o.get('mes', ''),
        lance_otimo=fx['otimo'],
        lance_bom=fx['bom'],
        lance_maximo=fx['maximo'],
        analise_aviso='Versão FIPE escolhida pela análise completa (fotos e ficha).',
        analise_estado='pronta',
    )
    return ''


# ── atualizar os lances da lista (protótipo aprovado em 06/12: design/prototipo-atualizar-lances.html) ──
# Leve: só a lista de lotes do site (1 consulta na Freitas), sem fichas nem fotos. No máximo 1 leitura a
# cada 30 s por leilão, não importa quantas pessoas toquem em "Atualizar" (o site não pode bloquear).

INTERVALO_LANCES = 30  # segundos


def lances_atualizar(*, leilao_id: int) -> dict[str, Any]:
    from datetime import timedelta

    from django.db.models import Q
    from django.utils import timezone

    from .portas import LeilaoNoSite, NaoDaParaLer

    leilao = Leilao.objects.select_related('leiloeiro').filter(pk=leilao_id).first()
    if leilao is None:
        raise ErroDeNegocio('leilao_inexistente', 'Leilão não encontrado.', 404)
    from . import dominio

    if not dominio.pode_atualizar_lances(leilao.link_site, leilao.leiloeiro.slug, leilao.codigo):
        raise ErroDeNegocio(
            'sem_atualizacao',
            'A Sodré bloqueia leitura automática: o lance do lote que está passando aparece no placar.'
            if leilao.leiloeiro.slug == 'sodre'
            else 'Este leilão não tem o link do site.',
            409,
        )
    agora = timezone.now()
    antes = leilao.lances_em
    # trava sem fila: só quem conseguir marcar o horário lê o site; os outros recebem o que já está gravado
    ganhou = (
        Leilao.objects.filter(pk=leilao_id)
        .filter(Q(lances_em__isnull=True) | Q(lances_em__lt=agora - timedelta(seconds=INTERVALO_LANCES)))
        .update(lances_em=agora)
    )
    if not ganhou:
        return {'lances_em': antes, 'novos': [], 'leu': False}
    site = _site()
    try:
        achado = (
            site.reconhecer(leilao.link_site)
            if leilao.link_site
            else LeilaoNoSite(leilao.leiloeiro.slug, leilao.leiloeiro.nome, leilao.codigo)
        )
        if not achado:
            raise NaoDaParaLer('não reconheci o link do leilão')
        do_site = site.lotes(achado)
    except (NaoDaParaLer, OSError) as erro:
        Leilao.objects.filter(pk=leilao_id).update(lances_em=antes)
        raise ErroDeNegocio('site_nao_respondeu', f'O site não respondeu ({erro}).', 502) from None
    nossos = {lt.numero: lt for lt in Lote.objects.filter(leilao_id=leilao_id)}
    novos = []
    for lt in do_site:
        lote = nossos.get(lt.numero)
        if lote is None or lt.lance_inicial is None:
            continue
        if lote.lance_inicial == lt.lance_inicial and lote.ja_tem_lance == lt.ja_tem_lance:
            continue
        if lt.ja_tem_lance and (lote.lance_inicial is None or lt.lance_inicial > lote.lance_inicial):
            novos.append(lote.id)
        Lote.objects.filter(pk=lote.pk).update(lance_inicial=lt.lance_inicial, ja_tem_lance=lt.ja_tem_lance)
    return {'lances_em': agora, 'novos': novos, 'leu': True}
