"""Endpoints HTTP: finos. Recebem, chamam consulta ou serviço, devolvem."""

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from ninja import File, Router
from ninja.files import UploadedFile
from ninja.security import django_auth

from nucleo.erros import ErroDeNegocio

from . import consultas, servicos
from .esquemas import (
    Agenda,
    FavoritoSaida,
    LancesAtualizados,
    LeilaoCriado,
    LeilaoGuardadoSaida,
    LeilaoNaLista,
    LeilaoNovo,
    LoteNovo,
)
from .models import Foto, Leilao

rotas = Router(tags=['leilões'])


@rotas.get('/', response=list[LeilaoNaLista])
def lista(request):
    return consultas.leiloes_proximos()


@rotas.get('/{leilao_id}/agenda', response=Agenda)
def agenda(request, leilao_id: int):
    get_object_or_404(Leilao, pk=leilao_id)
    return consultas.agenda_do_leilao(leilao_id=leilao_id, pessoa=request.user)


@rotas.post('/{leilao_id}/lances', response=LancesAtualizados)
def atualizar_lances(request, leilao_id: int):
    """Lê de novo só os lances da lista no site (leve). No máximo 1 leitura a cada 30 s por leilão."""
    return servicos.lances_atualizar(leilao_id=leilao_id)


@rotas.post('/lotes/{lote_id}/favorito', response=FavoritoSaida, auth=django_auth)
def favoritar(request, lote_id: int):
    return {'lote_id': lote_id, 'favorito': servicos.favorito_alternar(pessoa=request.user, lote_id=lote_id)}


def _so_equipe(request) -> None:
    """Cadastrar leilão é coisa da equipe (is_staff), não de quem assiste."""
    if not request.user.is_staff:
        raise ErroDeNegocio('sem_permissao', 'Só a equipe cadastra leilão.', 403)


@rotas.post('/', response=LeilaoCriado, auth=django_auth)
def criar(request, entrada: LeilaoNovo):
    _so_equipe(request)
    return {'id': servicos.leilao_salvar(dados=entrada.model_dump())}


@rotas.put('/{leilao_id}', response=LeilaoCriado, auth=django_auth)
def corrigir(request, leilao_id: int, entrada: LeilaoNovo):
    _so_equipe(request)
    return {'id': servicos.leilao_salvar(leilao_id=leilao_id, dados=entrada.model_dump())}


@rotas.put('/{leilao_id}/lotes', response=Agenda, auth=django_auth)
def salvar_lotes(request, leilao_id: int, lotes: list[LoteNovo]):
    _so_equipe(request)
    servicos.lotes_salvar(leilao_id=leilao_id, lotes=[lote.model_dump() for lote in lotes])
    return consultas.agenda_do_leilao(leilao_id=leilao_id, pessoa=request.user)


@rotas.get('/fotos/{foto_id}', include_in_schema=False)
def foto(request, foto_id: int):
    """A foto em si. Pode ficar guardada no navegador: uma foto nunca muda (trocar = foto nova)."""
    f = get_object_or_404(Foto, pk=foto_id)
    resposta = FileResponse(f.arquivo.open('rb'))
    resposta['Cache-Control'] = 'public, max-age=31536000, immutable'
    return resposta


@rotas.post('/lotes/{lote_id}/fotos', response=Agenda, auth=django_auth)
def enviar_fotos(request, lote_id: int, fotos: list[UploadedFile] = File(...)):  # noqa: B008
    _so_equipe(request)
    servicos.fotos_adicionar(lote_id=lote_id, arquivos=fotos)
    leilao_id = Foto.objects.filter(lote_id=lote_id).values_list('lote__leilao_id', flat=True).first()
    return consultas.agenda_do_leilao(leilao_id=leilao_id, pessoa=request.user)


@rotas.delete('/fotos/{foto_id}', response={204: None}, auth=django_auth)
def apagar_foto(request, foto_id: int):
    _so_equipe(request)
    servicos.foto_apagar(foto_id=foto_id)
    return 204, None


@rotas.get('/painel', response=list[LeilaoGuardadoSaida], auth=django_auth)
def no_painel(request):
    """Leilões que já estão no banco do painel atual (inclusive os que já passaram)."""
    _so_equipe(request)
    trazidos = dict(Leilao.objects.exclude(painel_id=None).values_list('painel_id', 'id'))
    return [{**g.__dict__, 'ja_trazido': trazidos.get(g.id)} for g in servicos._banco().listar()]


@rotas.post('/painel/{painel_id}', response=LeilaoCriado, auth=django_auth)
def trazer_do_painel(request, painel_id: int):
    _so_equipe(request)
    return {'id': servicos.leilao_do_painel(painel_id=painel_id)}


@rotas.post('/{leilao_id}/importar', response=LeilaoCriado, auth=django_auth)
def importar_de_novo(request, leilao_id: int):
    """Busca os lotes de novo (no banco do painel ou no site)."""
    _so_equipe(request)
    return {'id': servicos.leilao_salvar(leilao_id=leilao_id, dados={})}


@rotas.post('/lotes/{lote_id}/analise', response={202: None}, auth=django_auth)
def pedir_analise(request, lote_id: int):
    """Análise grátis (sem IA): FIPE oficial + regras. Roda na fila; a ficha mostra quando fica pronta."""
    servicos.pedir_analise(lote_id=lote_id)
    return 202, None
