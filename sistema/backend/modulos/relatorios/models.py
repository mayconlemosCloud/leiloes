from django.conf import settings
from django.db import models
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

    def __str__(self) -> str:
        return f'Relatório do lote {self.lote_id} ({self.estado})'

    @transition(field=estado, source=Estado.NA_FILA, target=Estado.GERANDO)
    def comecar(self) -> None:
        self.passo, self.total, self.agora = 0, 0, 'Começando'

    @transition(field=estado, source=Estado.GERANDO, target=Estado.GERANDO)
    def avancar(self, *, passo: int, total: int, agora: str) -> None:
        self.passo, self.total, self.agora = passo, total, agora

    @transition(field=estado, source=Estado.GERANDO, target=Estado.PRONTO)
    def concluir(self, *, conteudo: dict) -> None:
        self.conteudo, self.passo, self.agora = conteudo, self.total, ''

    @transition(field=estado, source=[Estado.NA_FILA, Estado.GERANDO], target=Estado.FALHOU)
    def falhar(self, *, motivo: str) -> None:
        self.agora = motivo

    @transition(field=estado, source=Estado.PRONTO, target=Estado.NA_FILA)
    def refazer(self, *, pergunta: str = '') -> None:
        self.tentativa += 1
        self.passo, self.total, self.agora, self.pergunta = 0, 0, '', pergunta.strip()[:1000]

    @transition(field=estado, source=Estado.FALHOU, target=Estado.NA_FILA)
    def tentar_de_novo(self) -> None:
        self.tentativa += 1
        self.passo, self.total, self.agora = 0, 0, ''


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
