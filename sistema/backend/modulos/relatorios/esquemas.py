from datetime import datetime
from typing import Literal

from ninja import Schema

from nucleo.tipos import Reais

EstadoNaTela = Literal['sem_relatorio', 'na_fila', 'gerando', 'pronto', 'falhou']


class AndamentoRelatorio(Schema):
    """Vai pelo tempo real, no canal pessoal de quem pediu."""

    lote_id: int
    estado: EstadoNaTela
    passo: int
    total: int
    agora: str
    versao: int
    travado: bool = False  # fila da IA desligada ou IA sem dar notícia: a tela avisa em vermelho
    ia: str = ''  # quem está fazendo: "ChatGPT / Codex · gpt-6.2-sol"
    etapas: list[str] = []  # o que a IA já fez, em ordem (a atual é "agora")
    pedido_em: datetime | None = None
    comecou_em: datetime | None = None  # quando a IA pegou o pedido


class StatusRelatorio(AndamentoRelatorio):
    """O mesmo andamento, mais se a pessoa tem acesso. É o que etiqueta, botão e ficha leem."""

    meu: bool


class AchadoSaida(Schema):
    tipo: Literal['ruim', 'aviso', 'bom']
    titulo: str
    detalhe: str


class MargemSaida(Schema):
    venda_rapida: Reais
    sem_pressa: Reais
    corte_rapido: Reais
    corte_sem_pressa: Reais
    anuncios: int
    coletado_em: datetime


class Peca(Schema):
    peca: str
    confirmado: bool = True
    preco_min: float | None = None
    preco_max: float | None = None
    link: str | None = None
    obs: str = ''  # "conferir compatibilidade", "a ponte do Chrome não respondeu"...


class ComLink(Schema):
    titulo: str
    explicacao: str = ''
    custo: str | None = None
    fonte: str | None = None


class FotoVista(Schema):
    foto: str
    o_que_vi: str


class Fato(Schema):
    """origem, documento, estado e edital (pedido v2): o que a IA achou, de onde tirou e quão certa está."""

    grupo: str  # Origem | Documento | Estado | Edital
    texto: str
    base: str = ''  # ficha, edital, foto N, pesquisa, conta
    certeza: str = ''  # certo | provável | suspeita


class MercadoResumo(Schema):
    onde_procurou: str = ''
    data_pesquisa: str = ''
    lacunas: str = ''
    revende: str = ''  # rápido | normal | devagar
    seguro: str = ''
    tendencia_preco: str = ''


class Parecer(Schema):
    """a análise completa como a IA escreveu (com os links), para a tela mostrar igual ao painel atual."""

    veredito: str = ''
    nota: float | None = None
    nota_descontos: list[str] = []
    resumo: str = ''
    fatos: list[Fato] = []
    pontos_fortes: list[ComLink] = []
    mercado: MercadoResumo | None = None
    historico: str = ''
    ate_onde_ir: str = ''
    riscos: list[ComLink] = []
    problemas_do_modelo: list[ComLink] = []
    pecas: list[Peca] = []
    custo_reparo_estimado: str = ''
    na_visita: list[str] = []
    nao_deu_para_ver: list[str] = []
    fotos_vistas: list[FotoVista] = []
    fontes: list[str] = []
    fonte_ia: str = ''


class Faixa(Schema):
    chave: Literal['otima', 'boa', 'apertada', 'no_limite']
    nome: str
    como: str
    prazo: str
    revenda: float
    sobra_atual: float | None  # revenda − (lance + comissão + taxa) no lance de agora
    sobra_max: float | None  # ... no lance máximo
    empata: float  # lance em que a sobra é zero


class Anuncio(Schema):
    titulo: str
    preco: float
    km: float | None = None
    local: str = ''
    link: str | None = None
    de_leilao: bool = False


class Conserto(Schema):
    """fica FORA da conta: só ideia para decidir."""

    pecas_min: float | None = None
    pecas_max: float | None = None
    texto: str = ''


class CortesDeLance(Schema):
    """maior lance de cada faixa (comissão e taxa já descontadas; garante o lucro mínimo)."""

    otimo: float
    bom: float
    apertado: float


class MercadoOlx(Schema):
    mediana: float
    minimo: float | None = None  # do mais barato ao mais caro (só com os anúncios da IA)
    maximo: float | None = None
    anuncios: int
    link: str | None = None


class Venda(Schema):
    chave: Literal['otima', 'boa', 'apertada', 'no_limite']
    como: str
    prazo: str
    revenda: float
    sobra: float
    sobra_pct: float


class Simulacao(Schema):
    """se comprar neste lance (o da live ou o "e se eu der")."""

    lance: float
    comissao: float
    taxa: float
    total: float
    zona: Literal['otimo', 'bom', 'apertado', 'ultrapassou']
    zona_texto: str
    vendas: list[Venda]  # do mais rápido (repasse) ao mais lento


class Revenda(Schema):
    """Por quanto você revende: 4 faixas calculadas aqui com os anúncios que a IA trouxe e as premissas."""

    etiqueta: str  # Medido | Medido por pares | Estimado
    explicacao: str
    desconto: float | None  # fração tirada do preço do comum (None = anúncios de leilão direto)
    lance_atual: float | None
    lance_max: float | None
    total_atual: float | None  # o que sai do bolso no lance de agora
    total_max: float | None
    comissao_pct: float
    taxa: float
    faixas: list[Faixa]
    faixa_ia: str | None = None  # em qual faixa a IA acha que ESTE veículo vende
    faixa_ia_por_que: str = ''
    conserto: Conserto | None = None
    anuncios: list[Anuncio] = []
    so_otima_sobra: bool = False  # alerta: só sobra vendendo na ótima
    cortes: CortesDeLance
    lucro_minimo_pct: float
    comum: MercadoOlx | None = None  # contra quem você disputa: carro sem leilão
    leilao: MercadoOlx | None = None
    preco_alvo: float  # por quanto o seu (de leilão) precisa sair: preço do meio da base
    vantagem: float | None = None  # quanto mais barato que o comum
    vantagem_pct: float | None = None
    simulacao: Simulacao | None = None


class RevendaDoLote(Schema):
    lote_id: int
    revenda: Revenda | None


class RelatorioCompleto(Schema):
    lote_id: int
    achados: list[AchadoSaida]
    margem: MargemSaida | None
    parecer: Parecer | None = None
    revenda: Revenda | None = None


class PerguntaDaConversa(Schema):
    id: int
    bloco: str
    texto: str
    estado: Literal['na_fila', 'respondendo', 'pronta', 'falhou']
    agora: str
    resposta: str
    base: str
    corrigir: bool
    ia: str
    criado_em: datetime


class PerguntaNova(Schema):
    bloco: str
    texto: str
