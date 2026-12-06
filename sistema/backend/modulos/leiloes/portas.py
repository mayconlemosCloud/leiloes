"""O que o módulo espera de quem lê o site do leiloeiro. Um adaptador para todos (Freitas, VIP, Sodré):
o cadastro só tem o link do leilão, e o adaptador descobre de quem é."""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class LeilaoNoSite:
    leiloeiro: str  # slug: freitas, vip, sodre
    leiloeiro_nome: str  # "Freitas Leiloeiro"
    codigo: str  # código do leilão no site
    nome: str = ''
    comissao_pct: Decimal = Decimal(5)
    taxa_padrao: Decimal | None = None


@dataclass(frozen=True)
class LoteNoSite:
    numero: int
    titulo: str
    ano: int | None = None
    lance_inicial: Decimal | None = None  # ou o lance atual, se ja_tem_lance
    ja_tem_lance: bool = False
    link: str = ''
    ref: str = ''  # endereço do lote no site (para pedir a ficha depois)
    # quando vem do banco do painel atual, a ficha já vem junto (sem consultar o site)
    fipe: Decimal | None = None
    taxa: Decimal | None = None
    descricao: str = ''
    lance_otimo: Decimal | None = None
    lance_bom: Decimal | None = None
    lance_maximo: Decimal | None = None
    modelo_fipe: str = ''
    favorito: bool = False  # marcado com estrela no painel atual
    parecer: dict | None = None  # análise completa (IA) já feita no painel atual
    mercado: tuple = ()  # preços da OLX que o painel atual já leu: ({tipo, mediana, n, exemplo, link, busca},)


@dataclass(frozen=True)
class FichaNoSite:
    descricao: str = ''
    taxa: Decimal | None = None
    fotos: list[str] = field(default_factory=list)  # endereços das fotos


class NaoDaParaLer(Exception):
    """O site não deixa ler agora (bloqueio de robô, limite, página mudou). A mensagem vai para a tela."""


class SiteDoLeiloeiro(Protocol):
    def reconhecer(self, link: str) -> LeilaoNoSite | None: ...
    def lotes(self, leilao: LeilaoNoSite) -> list[LoteNoSite]: ...
    def ficha(self, leilao: LeilaoNoSite, lote: LoteNoSite) -> FichaNoSite: ...
    def fotos(self, leilao: LeilaoNoSite, lote: LoteNoSite) -> list[str]: ...


@dataclass(frozen=True)
class LeilaoGuardado:
    """Leilão que já está no banco do painel atual (inclusive os que já passaram e não têm mais link)."""

    id: int
    nome: str
    data: str | None
    leiloeiro: str  # freitas, vip, sodre
    codigo: str  # código no site do leiloeiro
    video: str  # código do vídeo no YouTube ('' se não tem)
    lotes: int


class BancoAnterior(Protocol):
    """O banco do painel atual (só leitura)."""

    def disponivel(self) -> bool: ...
    def listar(self) -> list[LeilaoGuardado]: ...
    def achar(self, leiloeiro: str, codigo: str) -> LeilaoGuardado | None: ...
    def buscar(self, id: int) -> LeilaoGuardado | None: ...
    def fotos_do_lote(self, id: int, numero: int) -> list[str]: ...
    def lotes(self, id: int) -> list[LoteNoSite]: ...
