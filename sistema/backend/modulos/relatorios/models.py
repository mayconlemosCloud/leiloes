from django.conf import settings
from django.db import models
from django.utils import timezone
from django_fsm import ConcurrentTransitionMixin, FSMField, transition

from nucleo.modelos import ModeloBase


class Relatorio(ConcurrentTransitionMixin, ModeloBase):
    """Um por lote. O estado só muda por transição (não dá para pular de "na fila" para "pronto"),
    e dois trabalhadores não gravam um por cima do outro (ConcurrentTransitionMixin)."""

    class Estado(models.TextChoices):
        NA_FILA = 'na_fila', 'Na fila'
        GERANDO = 'gerando', 'Gerando'
        PRONTO = 'pronto', 'Pronto'
        FALHOU = 'falhou', 'Falhou'

    lote = models.OneToOneField('leiloes.Lote', on_delete=models.CASCADE, related_name='+')
    estado = FSMField(default=Estado.NA_FILA, choices=Estado.choices, protected=True)
    passo = models.PositiveSmallIntegerField(default=0)
    total = models.PositiveSmallIntegerField(default=0)
    agora = models.CharField(max_length=200, blank=True)
    conteudo = models.JSONField(null=True, blank=True)
    tentativa = models.PositiveSmallIntegerField(default=1)
    versao = models.PositiveIntegerField(default=0)
    # revisão pedida pela equipe ao refazer ("confira de novo o para-brisa"): a IA continua a mesma conversa
    pergunta = models.CharField(max_length=1000, blank=True)
    # o que a tela mostra enquanto gera (protótipo v6): quando foi pedido, quando a IA pegou, qual IA
    # está fazendo e as etapas já feitas ("✓ Olhando a foto 1 de 6", "✓ Pesquisando: ...")
    pedido_em = models.DateTimeField(null=True, blank=True)
    comecou_em = models.DateTimeField(null=True, blank=True)
    ia = models.CharField(max_length=120, blank=True)
    etapas = models.JSONField(default=list, blank=True)

    MAX_ETAPAS = 40

    def __str__(self) -> str:
        return f'Relatório do lote {self.lote_id} ({self.estado})'

    def _zerar_andamento(self) -> None:
        self.passo, self.total, self.agora, self.etapas, self.ia = 0, 0, '', [], ''
        self.pedido_em, self.comecou_em = timezone.now(), None

    @transition(field=estado, source=Estado.NA_FILA, target=Estado.GERANDO)
    def comecar(self) -> None:
        self.passo, self.total, self.agora, self.etapas = 0, 0, 'Começando', []
        self.comecou_em = timezone.now()

    @transition(field=estado, source=Estado.GERANDO, target=Estado.GERANDO)
    def avancar(self, *, passo: int, total: int, agora: str) -> None:
        # a etapa que estava "agora" vira feita (sem repetir a mesma frase seguida)
        if self.agora and self.agora != agora and (not self.etapas or self.etapas[-1] != self.agora):
            self.etapas = [*self.etapas, self.agora][-self.MAX_ETAPAS :]
        self.passo, self.total, self.agora = passo, total, agora

    @transition(field=estado, source=Estado.GERANDO, target=Estado.PRONTO)
    def concluir(self, *, conteudo: dict) -> None:
        if self.agora and (not self.etapas or self.etapas[-1] != self.agora):
            self.etapas = [*self.etapas, self.agora][-self.MAX_ETAPAS :]
        self.conteudo, self.passo, self.agora = conteudo, self.total, ''

    @transition(field=estado, source=[Estado.NA_FILA, Estado.GERANDO], target=Estado.FALHOU)
    def falhar(self, *, motivo: str) -> None:
        self.agora = motivo

    @transition(field=estado, source=Estado.PRONTO, target=Estado.NA_FILA)
    def refazer(self, *, pergunta: str = '') -> None:
        self.tentativa += 1
        self._zerar_andamento()
        self.pergunta = pergunta.strip()[:1000]

    @transition(field=estado, source=Estado.FALHOU, target=Estado.NA_FILA)
    def tentar_de_novo(self) -> None:
        self.tentativa += 1
        self._zerar_andamento()


class Acesso(ModeloBase):
    """A pessoa que pediu. O crédito dela fica reservado até o relatório ficar pronto ou falhar."""

    class Credito(models.TextChoices):
        RESERVADO = 'reservado', 'Reservado'
        USADO = 'usado', 'Usado'
        DEVOLVIDO = 'devolvido', 'Devolvido'

    relatorio = models.ForeignKey(Relatorio, on_delete=models.CASCADE, related_name='acessos')
    pessoa = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    credito = models.CharField(max_length=10, choices=Credito.choices)
    motivo_credito = models.CharField(max_length=120)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['relatorio', 'pessoa'], name='acesso_unico')]

    def __str__(self) -> str:
        return f'{self.pessoa_id} → {self.relatorio_id} ({self.credito})'


class BuscaPeca(ModeloBase):
    """Uma busca de peça no Mercado Livre feita pelo Chrome do comprador (o site bloqueia a IA e o servidor).
    O sistema abre a busca com o token; a ponte do Tampermonkey devolve os anúncios que a página mostrou."""

    relatorio = models.ForeignKey(Relatorio, on_delete=models.CASCADE, related_name='+')
    indice = models.PositiveSmallIntegerField()  # posição da peça em parecer.pecas
    busca = models.CharField(max_length=200)
    token = models.CharField(max_length=40, unique=True)
    anuncios = models.JSONField(null=True, blank=True)
    respondido_em = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f'{self.busca} ({"respondida" if self.respondido_em else "esperando"})'


class Pergunta(ModeloBase):
    """A conversa sobre a análise (protótipo design/prototipo-perguntar-analise.html): cada pergunta é sobre um
    bloco do relatório. Fica salva no lote, por pessoa. Não muda a análise: corrigir é o "Refazer"."""

    class Estado(models.TextChoices):
        NA_FILA = 'na_fila', 'Na fila'
        RESPONDENDO = 'respondendo', 'Respondendo'
        PRONTA = 'pronta', 'Pronta'
        FALHOU = 'falhou', 'Falhou'

    relatorio = models.ForeignKey(Relatorio, on_delete=models.CASCADE, related_name='perguntas')
    pessoa = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    bloco = models.CharField(max_length=40)
    texto = models.CharField(max_length=1000)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.NA_FILA)
    agora = models.CharField(max_length=200, blank=True)
    resposta = models.TextField(blank=True)
    base = models.CharField(max_length=500, blank=True)
    corrigir = models.BooleanField(default=False)
    ia = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ['criado_em']

    def __str__(self) -> str:
        return self.texto[:60]
