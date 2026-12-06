from django.contrib import admin

from .models import Acesso, Relatorio


class AcessoEmLinha(admin.TabularInline):
    model = Acesso
    extra = 0
    readonly_fields = ['pessoa', 'credito', 'motivo_credito']
    can_delete = False


@admin.register(Relatorio)
class RelatorioAdmin(admin.ModelAdmin):
    """O estado só muda por transição, nunca pelo admin."""

    list_display = ['lote', 'estado', 'passo', 'total', 'tentativa', 'versao', 'atualizado_em']
    list_filter = ['estado']
    readonly_fields = ['estado', 'passo', 'total', 'agora', 'conteudo', 'tentativa', 'versao']
    inlines = [AcessoEmLinha]
