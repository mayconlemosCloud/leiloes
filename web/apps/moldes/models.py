"""Molde de tela: onde ficam lote, lance, fase e título no vídeo de cada leiloeiro.

As regiões ficam em FRAÇÃO da imagem (0 a 1), para servir em qualquer resolução:
    {"topo": [x0, y0, x1, y1], ...}
Leiloeiro mudou a tela? Edita o molde no admin (vira versão nova); o navegador baixa o novo.
"""
from django.core.exceptions import ValidationError
from django.db import models

REGIOES_CONHECIDAS = ('topo', 'fase', 'caixa', 'titulo')


def validar_regioes(regioes):
    if not isinstance(regioes, dict) or not regioes:
        raise ValidationError('regiões: um objeto {"nome": [x0, y0, x1, y1]}')
    for nome, r in regioes.items():
        if nome not in REGIOES_CONHECIDAS:
            raise ValidationError(f'região desconhecida: {nome} (use {", ".join(REGIOES_CONHECIDAS)})')
        if not (isinstance(r, list) and len(r) == 4 and all(isinstance(v, (int, float)) for v in r)):
            raise ValidationError(f'{nome}: precisa de 4 números')
        x0, y0, x1, y1 = r
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise ValidationError(f'{nome}: frações entre 0 e 1, com x0 < x1 e y0 < y1')


class Molde(models.Model):
    leiloeiro = models.ForeignKey('leiloes.Leiloeiro', on_delete=models.CASCADE, related_name='moldes')
    versao = models.PositiveIntegerField(default=1)
    ativo = models.BooleanField(default=True)
    regioes = models.JSONField(validators=[validar_regioes])
    observacao = models.CharField(max_length=200, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['leiloeiro', 'versao'], name='molde_versao_unica'),
            models.UniqueConstraint(fields=['leiloeiro'], condition=models.Q(ativo=True), name='um_molde_ativo_por_leiloeiro'),
        ]
        ordering = ['leiloeiro', '-versao']

    def __str__(self):
        return f'{self.leiloeiro} v{self.versao}{"" if self.ativo else " (inativo)"}'

    def como_json(self):
        return {'leiloeiro': self.leiloeiro.slug, 'versao': self.versao, 'regioes': self.regioes}
