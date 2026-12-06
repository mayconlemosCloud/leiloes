"""O que o módulo espera de uma IA. Quem faz o trabalho (o Claude do PC, igual ao painel atual) segue esta porta."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal, Protocol


@dataclass(frozen=True)
class LoteParaAnalise:
    """Tudo o que o sistema sabe do lote: é o que a IA recebe (a mesma coisa que o painel atual manda)."""

    id: int
    titulo: str
    fipe: Decimal | None
    numero: int = 0
    leilao: str = ''
    ano: int | None = None
    link: str = ''
    descricao: str = ''  # ficha do lote no site
    fotos: tuple[str, ...] = ()  # endereços das fotos
    conta: dict = field(default_factory=dict)  # FIPE, versão, ótimo/bom/máximo, taxa, aviso
    versoes: tuple[str, ...] = ()  # versões FIPE que a IA pode escolher
    pergunta: str = ''  # revisão pedida ao refazer
    mercado: dict = field(default_factory=dict)  # preço de mercado (OLX/pesquisa): comum e de leilão
    anterior: dict | None = None  # o parecer anterior (para a revisão continuar a mesma conversa)
    tipo: str = 'carro'  # carro | moto
    edital: str = ''  # link do edital
    cidade: str = 'RJ'  # onde o comprador revende (premissas)
    comissao_pct: Decimal = Decimal(5)
    min_anuncios: int = 5  # com menos, a IA amplia a busca
    historico: str = ''  # arremates parecidos (o sistema ainda não guarda)


@dataclass(frozen=True)
class Andamento:
    """O que a IA está fazendo agora. Vira o "Olhando a foto 7 de 15" em todas as telas."""

    passo: int
    total: int
    agora: str


@dataclass(frozen=True)
class Achado:
    tipo: Literal['ruim', 'aviso', 'bom']
    titulo: str
    detalhe: str


@dataclass(frozen=True)
class Resultado:
    achados: tuple[Achado, ...]
    venda_rapida: Decimal | None
    sem_pressa: Decimal | None
    anuncios: int
    fonte: str
    parecer: dict | None = None  # o parecer inteiro da IA (veredito, riscos, fotos vistas, peças, fontes...)


class AnalistaIA(Protocol):
    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]: ...


class NavegadorDoComprador(Protocol):
    """Abre uma página no Chrome do comprador (onde a ponte do Tampermonkey lê o que o site mostra)."""

    def abrir(self, url: str) -> bool: ...


@dataclass(frozen=True)
class PerguntaParaIA:
    """Uma pergunta da conversa sobre um bloco da análise: a IA responde com o que a análise já levantou."""

    veiculo: str
    bloco: str  # nome do bloco ("Mercado de revenda")
    texto: str
    parecer: dict  # a análise completa como a IA escreveu
    sistema: dict  # as contas do sistema (faixas de revenda, cortes, lance de agora): a IA explica, não refaz
    historico: tuple[tuple[str, str], ...] = ()  # (pergunta, resposta) anteriores da mesma pessoa
    lote_id: int = 0
    fotos: tuple[str, ...] = ()  # as fotos do lote: a IA olha de novo quando a pergunta pede
    links: tuple[str, ...] = ()  # página do lote e edital, para a IA abrir e conferir


@dataclass(frozen=True)
class Resposta:
    texto: str
    base: str  # de onde saiu: foto N, ficha, edital, link, conta do sistema, ou "não sei"
    corrigir: bool = False  # a resposta mostra um erro na análise


class ConversaIA(Protocol):
    def responder(self, pergunta: PerguntaParaIA) -> Iterator[Andamento | Resposta]: ...
