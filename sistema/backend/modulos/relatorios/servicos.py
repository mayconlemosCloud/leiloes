import logging
import secrets
import time
from dataclasses import asdict
from functools import partial
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from modulos.configuracoes import api as configuracoes
from modulos.creditos import api as creditos
from modulos.leiloes import api as leiloes
from modulos.precos import api as precos
from nucleo.erros import ErroDeNegocio
from nucleo.tempo_real import canal_pessoal, publicar_apos_commit

from . import consultas, dominio
from .models import Acesso, BuscaPeca, Pergunta, Relatorio
from .portas import (
    AnalistaIA,
    Andamento,
    ConversaIA,
    LoteParaAnalise,
    NavegadorDoComprador,
    PerguntaParaIA,
)
from .tarefas import gerar_relatorio, responder_pergunta

logger = logging.getLogger(__name__)
Estado = Relatorio.Estado
Credito = Acesso.Credito


def _salvar_e_avisar(rel: Relatorio) -> None:
    """Grava com a versão nova e avisa, depois do commit, todo mundo que tem acesso."""
    rel.versao += 1
    rel.save()
    dado = {'tipo': 'relatorio'} | consultas.andamento_json(rel)
    for pessoa_id in rel.acessos.values_list('pessoa_id', flat=True):
        publicar_apos_commit(canal_pessoal(pessoa_id), dado)


def _largar_se_parou(rel: Relatorio) -> None:
    """Gerando sem notícia da IA há muito tempo (ex.: o sistema foi desligado no meio): marca como falha e
    devolve o crédito reservado, para o pedido poder começar de novo em vez de ficar "gerando" para sempre."""
    if rel.estado == Estado.GERANDO and timezone.now() - rel.atualizado_em > consultas.IA_CALADA:
        rel.falhar(motivo='A IA parou no meio, sem dar notícia. Começando de novo.')
        _devolver(rel)


@transaction.atomic
def relatorio_pedir(*, pessoa: Any, lote_id: int) -> dict[str, Any]:
    """Pedir duas vezes não cobra duas vezes. Se o relatório do lote já existe, entrega na hora."""
    if leiloes.lote_resumo(lote_id) is None:
        raise ErroDeNegocio('lote_inexistente', 'Lote não encontrado.', 404)

    rel, novo = Relatorio.objects.select_for_update().get_or_create(
        lote_id=lote_id, defaults={'pedido_em': timezone.now()}
    )
    enfileirar = novo
    _largar_se_parou(rel)
    if rel.estado == Estado.FALHOU:
        rel.tentar_de_novo()
        enfileirar = True

    acesso = Acesso.objects.filter(relatorio=rel, pessoa=pessoa).first()
    if getattr(pessoa, 'is_staff', False):
        # a equipe (admin) não usa crédito
        if acesso is None:
            Acesso.objects.create(
                relatorio=rel, pessoa=pessoa, credito=Credito.USADO, motivo_credito='equipe: sem crédito'
            )
    elif acesso is None or acesso.credito == Credito.DEVOLVIDO:
        motivo = f'relatorio:{rel.pk}:pessoa:{pessoa.pk}:tentativa:{rel.tentativa}'
        creditos.reservar(pessoa=pessoa, motivo=motivo)  # sem saldo: erro e nada fica gravado
        acesso, _ = Acesso.objects.update_or_create(
            relatorio=rel, pessoa=pessoa, defaults={'credito': Credito.RESERVADO, 'motivo_credito': motivo}
        )
        if rel.estado == Estado.PRONTO:
            creditos.usar(pessoa=pessoa, motivo=motivo)
            acesso.credito = Credito.USADO
            acesso.save(update_fields=['credito'])

    if enfileirar:
        transaction.on_commit(partial(gerar_relatorio.enqueue, relatorio_id=rel.pk))
    _salvar_e_avisar(rel)
    return consultas.status_dos_lotes(pessoa=pessoa, lote_ids=[lote_id])[0]


@transaction.atomic
def relatorio_refazer(*, pessoa: Any, lote_id: int, pergunta: str = '') -> dict[str, Any]:
    """Só a equipe: refaz a análise completa (como o "Refazer" do painel). Com pergunta, a IA confere de novo
    o que a pessoa pediu, continuando a mesma conversa."""
    if not getattr(pessoa, 'is_staff', False):
        raise ErroDeNegocio('so_equipe', 'Só a equipe pode refazer a análise.', 403)
    rel = Relatorio.objects.select_for_update().filter(lote_id=lote_id).first()
    if rel is not None:
        _largar_se_parou(rel)
    if rel is None or rel.estado not in (Estado.PRONTO, Estado.FALHOU):
        return relatorio_pedir(pessoa=pessoa, lote_id=lote_id)
    if rel.estado == Estado.PRONTO:
        rel.refazer(pergunta=pergunta)
    else:
        rel.tentar_de_novo()
        rel.pergunta = pergunta.strip()[:1000]
    if not Acesso.objects.filter(relatorio=rel, pessoa=pessoa).exists():
        Acesso.objects.create(
            relatorio=rel, pessoa=pessoa, credito=Credito.USADO, motivo_credito='equipe: sem crédito'
        )
    transaction.on_commit(partial(gerar_relatorio.enqueue, relatorio_id=rel.pk))
    _salvar_e_avisar(rel)
    return consultas.status_dos_lotes(pessoa=pessoa, lote_ids=[lote_id])[0]


def _cobrar(rel: Relatorio) -> None:
    for acesso in rel.acessos.filter(credito=Credito.RESERVADO).select_related('pessoa'):
        creditos.usar(pessoa=acesso.pessoa, motivo=acesso.motivo_credito)
        acesso.credito = Credito.USADO
        acesso.save(update_fields=['credito'])


def _devolver(rel: Relatorio) -> None:
    for acesso in rel.acessos.filter(credito=Credito.RESERVADO).select_related('pessoa'):
        creditos.devolver(pessoa=acesso.pessoa, motivo=acesso.motivo_credito)
        acesso.credito = Credito.DEVOLVIDO
        acesso.save(update_fields=['credito'])


def _mercado_para_ia(lote_id: int) -> dict:
    m = precos.mercado_do_lote(lote_id)
    return {
        t: {
            'mediana': str(v['mediana']),
            'anuncios': v['anuncios'],
            'exemplo': v['exemplo'],
            'fonte': v['fonte'],
        }
        for t, v in m.items()
        if t in ('comum', 'leilao') and v
    }


def relatorio_gerar(relatorio_id: int) -> None:
    """Roda no trabalhador. Cada passo da IA é gravado e avisado na hora; se algo quebrar, o crédito volta."""
    with transaction.atomic():
        rel = Relatorio.objects.select_for_update().get(pk=relatorio_id)
        if rel.estado != Estado.NA_FILA:
            return  # outro trabalhador já pegou, ou já terminou
        anterior = (rel.conteudo or {}).get('parecer')
        rel.comecar()
        rel.agora = 'Conferindo as fotos do lote e a ficha'
        _salvar_e_avisar(rel)
    minha = rel.tentativa  # se a pessoa pedir de novo no meio (IA calada), esta rodada para de gravar

    try:
        lote = leiloes.lote_para_ia(rel.lote_id)
        fotos = leiloes.fotos_para_analise(rel.lote_id, lote.fotos)
        analista: AnalistaIA = configuracoes.analista()
        nome_ia = configuracoes.nome_da_ia(analista)
        with transaction.atomic():
            rel = Relatorio.objects.select_for_update().get(pk=relatorio_id)
            rel.ia = nome_ia
            rel.avancar(
                passo=0, total=0, agora=f'Ficha lida e {len(fotos)} fotos separadas. Chamando {nome_ia}'
            )
            _salvar_e_avisar(rel)
        premissas = configuracoes.premissas_revenda()
        dados = LoteParaAnalise(
            id=lote.id,
            titulo=lote.titulo,
            fipe=lote.fipe,
            numero=lote.numero,
            leilao=lote.leilao,
            ano=lote.ano,
            link=lote.link,
            descricao=lote.descricao,
            fotos=fotos,
            conta=lote.conta,
            versoes=lote.versoes,
            pergunta=rel.pergunta,
            mercado=_mercado_para_ia(rel.lote_id),
            anterior=anterior if rel.pergunta else None,
            tipo=lote.tipo,
            edital=lote.edital,
            cidade=premissas['cidade'],
            comissao_pct=lote.comissao_pct,
            min_anuncios=premissas['min_anuncios'],
        )
        for item in analista.analisar(dados):
            parecer = None if isinstance(item, Andamento) else item.parecer
            if parecer:  # peça sem preço: a busca no Mercado Livre pelo Chrome do comprador (fora da trava)
                parecer = _pecas_pelo_chrome(
                    relatorio_id, minha, dict(parecer), f'{lote.titulo} {lote.ano or ""}'
                )
            with transaction.atomic():
                rel = Relatorio.objects.select_for_update().get(pk=relatorio_id)
                if rel.tentativa != minha or rel.estado != Estado.GERANDO:
                    return  # esta rodada foi largada (parou de dar notícia e pediram de novo)
                if isinstance(item, Andamento):
                    rel.avancar(passo=item.passo, total=item.total, agora=item.agora)
                else:
                    if item.venda_rapida is not None and item.sem_pressa is not None:
                        precos.registrar(
                            lote_id=rel.lote_id,
                            venda_rapida=item.venda_rapida,
                            sem_pressa=item.sem_pressa,
                            anuncios=item.anuncios,
                            fonte=item.fonte,
                        )
                    conteudo = {'achados': [asdict(a) for a in item.achados], 'fonte': item.fonte}
                    if parecer:
                        conteudo['parecer'] = parecer
                        if parecer is not item.parecer:  # a ponte trouxe preços: os achados saem de novo
                            conteudo['achados'] = dominio.achados_do_parecer(parecer)
                        ia = parecer.get('analise') or {}
                        # a versão FIPE que a IA viu nas fotos/ficha: o valor vem da tabela oficial, a faixa da regra
                        aviso = leiloes.aplicar_versao_da_ia(
                            rel.lote_id,
                            str(ia.get('modelo_fipe') or ''),
                            str(ia.get('perfil_desconto') or ''),
                        )
                        if aviso:
                            conteudo['aviso'] = aviso
                    rel.concluir(conteudo=conteudo)
                    _cobrar(rel)
                _salvar_e_avisar(rel)
        if rel.estado != Estado.PRONTO:
            raise RuntimeError('A IA terminou sem entregar o resultado.')
    except Exception as erro:
        logger.exception('Relatório %s falhou', relatorio_id)
        with transaction.atomic():
            rel = Relatorio.objects.select_for_update().get(pk=relatorio_id)
            if rel.tentativa == minha and rel.estado in (Estado.NA_FILA, Estado.GERANDO):
                rel.falhar(motivo=f'Não deu para terminar: {erro}'[:200])
                _devolver(rel)
                _salvar_e_avisar(rel)


# ── ponte do Mercado Livre (o site bloqueia robô: a busca abre no Chrome do comprador) ──

MAX_PECAS_PONTE = 6


def _avisar_passo(relatorio_id: int, minha: int, agora: str) -> bool:
    with transaction.atomic():
        rel = Relatorio.objects.select_for_update().get(pk=relatorio_id)
        if rel.tentativa != minha or rel.estado != Estado.GERANDO:
            return False
        rel.avancar(passo=rel.passo, total=rel.total, agora=agora)
        _salvar_e_avisar(rel)
    return True


def _pecas_pelo_chrome(relatorio_id: int, minha: int, parecer: dict, veiculo: str) -> dict:
    """Cada peça que a IA listou sem preço ou sem link: abre a busca do Mercado Livre no Chrome do comprador;
    a ponte do Tampermonkey devolve os anúncios e o sistema põe menor/maior preço e o link do mais barato.
    Sem Chrome/ponte (ou sem resposta), a peça fica como a IA deixou, com o motivo em "obs"."""
    pecas = [dict(x) if isinstance(x, dict) else x for x in parecer.get('pecas') or []]
    faltam = [
        i
        for i, x in enumerate(pecas)
        if isinstance(x, dict)
        and x.get('peca')
        and (not x.get('link') or dominio.numero(x.get('preco_min')) is None)
    ][:MAX_PECAS_PONTE]
    navegador: NavegadorDoComprador | None = configuracoes.navegador()
    if not faltam or navegador is None:
        return parecer
    from urllib.parse import quote

    for n, i in enumerate(faltam, 1):
        peca = pecas[i]
        busca = (
            str(peca.get('busca') or f'{peca["peca"]} {veiculo}').replace('mercado livre', '').strip()[:150]
        )
        if not _avisar_passo(
            relatorio_id,
            minha,
            f'Preço no Mercado Livre pelo seu Chrome: {peca["peca"]} ({n} de {len(faltam)})',
        ):
            break
        b = BuscaPeca.objects.create(
            relatorio_id=relatorio_id, indice=i, busca=busca, token=secrets.token_hex(12)
        )
        url = f'https://lista.mercadolivre.com.br/{quote(busca.replace(" ", "-"))}#sistema-ml={b.token}-{settings.PORTA_API}'
        if not navegador.abrir(url):
            peca['obs'] = 'sem preço: não achei o Chrome neste PC'
            break
        fim = time.monotonic() + settings.PONTE_ESPERA_S
        while time.monotonic() < fim:
            b.refresh_from_db()
            if b.respondido_em:
                break
            time.sleep(1)
        achado = dominio.preco_da_peca(b.anuncios or []) if b.respondido_em else None
        if achado:
            peca.update(achado)
            peca['obs'] = 'preço do Mercado Livre pelo seu Chrome: conferir compatibilidade'
        elif b.respondido_em:
            peca['obs'] = 'a busca no Mercado Livre não mostrou anúncio'
        else:  # sem resposta: a ponte não está instalada ou o Chrome não abriu; não adianta tentar as outras
            peca['obs'] = (
                'sem preço: a ponte do Chrome não respondeu (Tampermonkey com o script do Mercado Livre?)'
            )
            break
    return {**parecer, 'pecas': pecas}


def ponte_pecas_receber(*, token: str, anuncios: list[dict]) -> int:
    """a ponte do Tampermonkey devolve o que a busca do Mercado Livre mostrou. Só vale para busca aberta pelo
    sistema (token) e ainda não respondida."""
    limpos = [
        {
            'titulo': str(a.get('titulo') or '')[:200],
            'preco': dominio.numero(a.get('preco')),
            'link': str(a.get('link') or '')[:500],
        }
        for a in anuncios[:30]
        if isinstance(a, dict)
    ]
    n = BuscaPeca.objects.filter(token=token, respondido_em__isnull=True).update(
        anuncios=limpos, respondido_em=timezone.now()
    )
    if not n:
        raise ErroDeNegocio(
            'busca_desconhecida', 'Essa busca não foi aberta pelo sistema (ou já foi respondida).', status=404
        )
    return len(limpos)


# ── conversa sobre a análise (protótipo design/prototipo-perguntar-analise.html) ──

HISTORICO_CONVERSA = 6


def pergunta_fazer(*, pessoa: Any, lote_id: int, bloco: str, texto: str) -> dict[str, Any]:
    """Quem tem o relatório pronto pergunta sobre um bloco dele. Uma pergunta por vez (a IA leva até 1 min)."""
    texto = texto.strip()[:1000]
    if not texto:
        raise ErroDeNegocio('pergunta_vazia', 'Escreva a pergunta.')
    if bloco not in dominio.BLOCOS:
        raise ErroDeNegocio('bloco_desconhecido', 'Esse bloco do relatório não existe.')
    acesso = (
        Acesso.objects.select_related('relatorio').filter(pessoa=pessoa, relatorio__lote_id=lote_id).first()
    )
    if acesso is None or acesso.relatorio.estado != Estado.PRONTO:
        raise ErroDeNegocio('relatorio_indisponivel', 'Este relatório ainda não está com você.', 404)
    rel = acesso.relatorio
    pendentes = (Pergunta.Estado.NA_FILA, Pergunta.Estado.RESPONDENDO)
    if Pergunta.objects.filter(relatorio=rel, pessoa=pessoa, estado__in=pendentes).exists():
        raise ErroDeNegocio('pergunta_em_andamento', 'Espere a resposta da pergunta anterior.', 409)
    p = Pergunta.objects.create(relatorio=rel, pessoa=pessoa, bloco=bloco, texto=texto)
    transaction.on_commit(partial(responder_pergunta.enqueue, pergunta_id=p.pk))
    return consultas.pergunta_json(p)


def _sistema_para_conversa(lote_id: int, parecer: dict) -> dict:
    """as contas do sistema que a IA precisa explicar (sem os anúncios: esses já estão no parecer)."""
    r = consultas.revenda(lote_id, parecer) or {}
    s = r.get('simulacao') or {}
    return {
        'olx_carro_comum': r.get('comum'),
        'preco_alvo_carro_de_leilao': r.get('preco_alvo'),
        'desconto_de_leilao_pct': r.get('vantagem_pct'),
        'como_chegou_no_preco': r.get('explicacao'),
        'vende_por': {f['chave']: f.get('revenda') for f in r.get('faixas') or []},
        'lance_maximo_para_lucrar': r.get('cortes'),
        'lucro_minimo_pct': r.get('lucro_minimo_pct'),
        'lance_de_agora': s.get('lance'),
        'pagaria_no_lance_de_agora': s.get('total'),
        'comissao_pct': r.get('comissao_pct'),
        'taxa': r.get('taxa'),
        'regra_da_conta': 'total = lance + comissão + taxa; nunca frete, transferência nem conserto',
    }


def _gravar_pergunta(p: Pergunta, **campos) -> None:
    for k, v in campos.items():
        setattr(p, k, v)
    p.save()


def pergunta_responder(pergunta_id: int) -> None:
    """Roda na fila da IA. A IA responde com o que a análise já levantou (pesquisa só se a pessoa pedir)."""
    p = Pergunta.objects.select_related('relatorio').get(pk=pergunta_id)
    if p.estado != Pergunta.Estado.NA_FILA:
        return
    try:
        ia: ConversaIA = configuracoes.conversa()
        _gravar_pergunta(
            p, estado=Pergunta.Estado.RESPONDENDO, ia=configuracoes.nome_da_ia(ia), agora='Lendo a análise'
        )
        rel = p.relatorio
        parecer = (rel.conteudo or {}).get('parecer') or {}
        lote = leiloes.lote_para_ia(rel.lote_id)
        anteriores = list(
            Pergunta.objects.filter(relatorio=rel, pessoa_id=p.pessoa_id, estado=Pergunta.Estado.PRONTA)
            .exclude(pk=p.pk)
            .order_by('-criado_em')[:HISTORICO_CONVERSA]
        )
        pedido = PerguntaParaIA(
            veiculo=f'Lote {lote.numero}: {lote.titulo} {lote.ano or ""}'.strip(),
            bloco=dominio.BLOCOS.get(p.bloco, p.bloco),
            texto=p.texto,
            parecer=parecer,
            sistema=_sistema_para_conversa(rel.lote_id, parecer),
            historico=tuple((a.texto, a.resposta) for a in reversed(anteriores)),
            lote_id=rel.lote_id,
            fotos=leiloes.fotos_para_analise(rel.lote_id, lote.fotos),
            links=tuple(x for x in (lote.link, lote.edital) if x),
        )
        for item in ia.responder(pedido):
            if isinstance(item, Andamento):
                _gravar_pergunta(p, agora=item.agora[:200])
            else:
                _gravar_pergunta(
                    p,
                    estado=Pergunta.Estado.PRONTA,
                    resposta=item.texto,
                    base=item.base[:500],
                    corrigir=item.corrigir,
                    agora='',
                )
        if p.estado != Pergunta.Estado.PRONTA:
            raise RuntimeError('a IA terminou sem responder')
    except Exception as erro:
        logger.exception('Pergunta %s falhou', pergunta_id)
        _gravar_pergunta(p, estado=Pergunta.Estado.FALHOU, agora=f'Não deu para responder: {erro}'[:200])
