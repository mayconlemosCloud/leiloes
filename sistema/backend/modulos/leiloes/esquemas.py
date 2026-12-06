from datetime import datetime

from ninja import Schema

from nucleo.tipos import Reais


class LeilaoNaLista(Schema):
    id: int
    leiloeiro: str
    codigo: str
    nome: str
    inicio: datetime | None
    lotes: int


class LoteNaAgenda(Schema):
    id: int
    numero: int
    titulo: str
    tipo: str
    ano: int | None
    fipe: Reais | None
    lance_inicial: Reais | None
    ja_tem_lance: bool  # lance_inicial é o lance atual do site (já houve lance antes da live)
    taxa: Reais | None  # vazio = taxa padrão do leilão
    link: str  # página do lote no site do leiloeiro
    lance_otimo: Reais | None  # análise do painel (sem IA): ótimo até
    lance_bom: Reais | None  # bom até
    lance_maximo: Reais | None  # máximo
    modelo_fipe: str  # versão escolhida na FIPE
    codigo_fipe: str  # para conferir no site oficial (Pesquisa por código Fipe)
    fipe_mes: str  # mês da tabela
    analise_aviso: str  # ex.: versão incerta
    analise_estado: str  # '', na_fila, pronta, erro
    descricao: str  # texto do lote, digitado no cadastro (a busca procura nele)
    fotos: list[str]  # endereços das fotos, na ordem
    foto_ids: list[int]  # para a equipe apagar uma foto
    pagaria_inicial: Reais | None  # lance inicial + comissão + taxa (conta feita aqui, não na tela)
    favorito: bool


class Agenda(Schema):
    leilao_id: int
    leiloeiro: str
    codigo: str
    nome: str
    inicio: datetime | None
    link_live: str
    link_site: str
    link_edital: str
    importacao: str  # andamento da importação dos lotes ("Lendo fichas: 12 de 80")
    importando: bool
    lances_em: datetime | None = None  # de quando são os lances da lista
    atualiza_lances: bool = False  # dá para ler os lances de novo no site (a Sodré não deixa)
    comissao_pct: Reais
    taxa_padrao: Reais
    lotes: list[LoteNaAgenda]


class LancesAtualizados(Schema):
    lances_em: datetime | None
    novos: list[int]  # lotes cujo lance subiu nesta leitura
    leu: bool  # False = alguém leu há menos de 30 s; vale o que está gravado


class FavoritoSaida(Schema):
    lote_id: int
    favorito: bool


class LeilaoNovo(Schema):
    """Cadastro: só o nome e os dois links. Leiloeiro, comissão, taxa, lotes e fotos vêm do site
    (ou do banco do painel atual, se o leilão já estiver lá)."""

    nome: str = ''  # vazio = o nome que vier do site
    link_live: str = ''  # link do YouTube (live ou gravação)
    link_site: str = ''  # link do leilão no site do leiloeiro


class LeilaoGuardadoSaida(Schema):
    id: int
    nome: str
    data: str | None
    leiloeiro: str
    video: str
    lotes: int
    ja_trazido: int | None  # id do leilão no sistema novo, se já foi trazido


class LoteNovo(Schema):
    numero: int
    titulo: str
    tipo: str = 'carro'
    ano: int | None = None
    fipe: Reais | None = None
    lance_inicial: Reais | None = None
    taxa: Reais | None = None
    descricao: str = ''
    link: str = ''


class LeilaoCriado(Schema):
    id: int
