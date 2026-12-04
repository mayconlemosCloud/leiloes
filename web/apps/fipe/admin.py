from django.contrib import admin

from .models import PrecoFipe


@admin.register(PrecoFipe)
class PrecoFipeAdmin(admin.ModelAdmin):
    list_display = ('modelo', 'ano_modelo', 'combustivel', 'valor', 'mes_referencia', 'codigo_fipe')
    list_filter = ('mes_referencia', 'marca')
    search_fields = ('modelo', 'codigo_fipe')
