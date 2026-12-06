from ninja import Query, Router, Schema
from ninja.security import django_auth

from . import consultas, servicos
from .esquemas import RelatorioCompleto, RevendaDoLote, StatusRelatorio

rotas = Router(tags=['relatórios'])


@rotas.get('/status', response=list[StatusRelatorio])
def status(request, lotes: list[int] = Query(...)):  # noqa: B008
    """Status de vários lotes de uma vez (agenda, favoritos). Quem não entrou vê "sem relatório"."""
    return consultas.status_dos_lotes(pessoa=request.user, lote_ids=lotes)


@rotas.get('/revenda/{lote_id}', response=RevendaDoLote)
def revenda(request, lote_id: int, lance: float | None = None):
    """Calculadora ao vivo (sem IA): faixas de lance, comparativo da OLX e o que sobra no lance dado.
    Sem `lance`, usa o lance de agora no site."""
    return consultas.revenda_do_lote(pessoa=request.user, lote_id=lote_id, lance=lance)


@rotas.post('/{lote_id}/pedir', response=StatusRelatorio, auth=django_auth)
def pedir(request, lote_id: int):
    return servicos.relatorio_pedir(pessoa=request.user, lote_id=lote_id)


class Refazer(Schema):
    pergunta: str = ''


@rotas.post('/{lote_id}/refazer', response=StatusRelatorio, auth=django_auth)
def refazer(request, lote_id: int, corpo: Refazer):
    """Só a equipe. Refaz a análise completa; a pergunta (opcional) pede para conferir algo de novo."""
    return servicos.relatorio_refazer(pessoa=request.user, lote_id=lote_id, pergunta=corpo.pergunta)


@rotas.get('/{lote_id}', response=RelatorioCompleto, auth=django_auth)
def ver(request, lote_id: int):
    return consultas.relatorio_completo(pessoa=request.user, lote_id=lote_id)
