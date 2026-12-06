"""Avisos entre módulos sem um importar o outro (evita ciclo de dependência)."""

from django.dispatch import Signal

# leilões -> relatórios: um lote veio do painel atual com a análise completa já feita lá.
# argumentos: lote_id, parecer (dict), pessoas (lista de usuários da equipe)
parecer_do_painel = Signal()

# leilões -> preços: o painel atual já tinha lido o preço na OLX deste lote. argumentos: lote_id, mercado (lista)
mercado_do_painel = Signal()
