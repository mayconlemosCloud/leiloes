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


class ComLink(Schema):
    titulo: str
    explicacao: str = ''
    custo: str | None = None
    fonte: str | None = None


class FotoVista(Schema):
    foto: str
    o_que_vi: str


class Parecer(Schema):
    """a análise completa como a IA escreveu (com os links), para a tela mostrar igual ao painel atual."""

    veredito: str = ''
    resumo: str = ''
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


class RelatorioCompleto(Schema):
    lote_id: int
    achados: list[AchadoSaida]
    margem: MargemSaida | None
    parecer: Parecer | None = None
