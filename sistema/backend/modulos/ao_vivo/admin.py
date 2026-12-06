from django.contrib import admin

from .models import Leitura, Placar


@admin.register(Leitura)
class LeituraAdmin(admin.ModelAdmin):
    list_display = ['lida_em', 'leilao', 'lote_numero', 'lance', 'fase', 'origem']
    list_filter = ['origem']


@admin.register(Placar)
class PlacarAdmin(admin.ModelAdmin):
    list_display = ['leilao', 'lote_numero', 'lance', 'pagaria', 'versao', 'atualizado_em']
