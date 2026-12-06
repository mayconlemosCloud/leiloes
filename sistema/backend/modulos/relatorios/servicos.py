import logging
from dataclasses import asdict
from functools import partial
from typing import Any

from django.db import transaction
from django.utils import timezone

from modulos.configuracoes import api as configuracoes
from modulos.creditos import api as creditos
from modulos.leiloes import api as leiloes
from modulos.precos import api as precos
from nucleo.erros import ErroDeNegocio
from nucleo.tempo_real import canal_pessoal, publicar_apos_commit

from . import consultas
from .models import Acesso, Relatorio
from .portas import AnalistaIA, Andamento, LoteParaAnalise
from .tarefas import gerar_relatorio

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
                    if item.parecer:
                        conteudo['parecer'] = item.parecer
                        ia = item.parecer.get('analise') or {}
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
