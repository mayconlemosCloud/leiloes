from django.contrib import admin

from .models import Lancamento


@admin.register(Lancamento)
class LancamentoAdmin(admin.ModelAdmin):
    """Só leitura: o livro-razão não se edita."""

    list_display = ['criado_em', 'pessoa', 'tipo', 'quantidade', 'referencia']
    list_filter = ['tipo']

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
