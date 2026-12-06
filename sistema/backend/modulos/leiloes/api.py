"""FACHADA do módulo leilões: a única porta que os outros módulos podem usar.
Devolve dados prontos (dataclass congelada), nunca o model."""

from dataclasses import dataclass
from decimal import Decimal

from .models import Leilao, Lote


@dataclass(frozen=True)
class LoteResumo:
    id: int
    leilao_id: int
    numero: int
    titulo: str
    fipe: Decimal | None
    comissao_pct: Decimal
    taxa: Decimal
    ano: int | None = None
    modelo_fipe: str = ''
    lance_inicial: Decimal | None = None  # o lance de agora no site (ou o inicial)
    lance_maximo: Decimal | None = None  # o máximo da análise grátis


def _resumo(lote: Lote) -> LoteResumo:
    taxa = lote.taxa if lote.taxa is not None else lote.leilao.taxa_padrao
    return LoteResumo(
        id=lote.id,
        leilao_id=lote.leilao_id,
        numero=lote.numero,
        titulo=lote.titulo,
        fipe=lote.fipe,
        comissao_pct=lote.leilao.comissao_pct,
        taxa=taxa,
        ano=lote.ano,
        modelo_fipe=lote.modelo_fipe,
        lance_inicial=lote.lance_inicial,
        lance_maximo=lote.lance_maximo,
    )


def lote_resumo(lote_id: int) -> LoteResumo | None:
    lote = Lote.objects.select_related('leilao').filter(pk=lote_id).first()
    return _resumo(lote) if lote else None


def lote_por_numero(leilao_id: int, numero: int) -> LoteResumo | None:
    lote = Lote.objects.select_related('leilao').filter(leilao_id=leilao_id, numero=numero).first()
    return _resumo(lote) if lote else None


def leilao_existe(leilao_id: int) -> bool:
    return Leilao.objects.filter(pk=leilao_id).exists()


@dataclass(frozen=True)
class LoteParaIA:
    """o que a análise completa recebe: o mesmo que o painel atual manda para o Claude."""

    id: int
    numero: int
    leilao: str
    titulo: str
    ano: int | None
    link: str
    descricao: str
    fotos: tuple[str, ...]
    fipe: Decimal | None
    conta: dict
    versoes: tuple[str, ...]
    tipo: str = 'carro'
    edital: str = ''
    comissao_pct: Decimal = Decimal(5)


def lote_para_ia(lote_id: int) -> LoteParaIA | None:
    from . import servicos

    lote = Lote.objects.select_related('leilao').filter(pk=lote_id).first()
    if lote is None:
        return None
    conta = {
        'fipe': lote.fipe,
        'modelo_fipe': lote.modelo_fipe,
        'codigo_fipe': lote.codigo_fipe,
        'lance_otimo (70% do máximo)': lote.lance_otimo,
        'lance_bom (85%)': lote.lance_bom,
        'lance_maximo': lote.lance_maximo,
        'lance no site': lote.lance_inicial,
        'taxa do lote': lote.taxa if lote.taxa is not None else lote.leilao.taxa_padrao,
        'comissao_pct': lote.leilao.comissao_pct,
        'aviso': lote.analise_aviso,
    }
    return LoteParaIA(
        id=lote.id,
        numero=lote.numero,
        leilao=lote.leilao.nome or lote.leilao.codigo,
        titulo=lote.titulo,
        ano=lote.ano,
        link=lote.link,
        descricao=lote.descricao,
        fotos=tuple(f.url or f.arquivo.path for f in lote.fotos.order_by('ordem') if f.url or f.arquivo),
        fipe=lote.fipe,
        conta={k: (str(v) if isinstance(v, Decimal) else v) for k, v in conta.items() if v not in (None, '')},
        versoes=tuple(o['modelo'] for o in servicos.versoes_fipe(lote_id)),
        tipo=lote.tipo,
        edital=lote.leilao.link_edital,
        comissao_pct=lote.leilao.comissao_pct,
    )


def fotos_para_analise(lote_id: int, existentes: tuple[str, ...]) -> tuple[str, ...]:
    from . import servicos

    return servicos.fotos_para_analise(lote_id, existentes)


def aplicar_versao_da_ia(lote_id: int, modelo: str, perfil: str = '') -> str:
    from . import servicos

    return servicos.aplicar_versao_da_ia(lote_id, modelo, perfil)
