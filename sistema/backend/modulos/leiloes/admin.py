from django.contrib import admin

from .models import Favorito, Leilao, Leiloeiro, Lote


@admin.register(Leiloeiro)
class LeiloeiroAdmin(admin.ModelAdmin):
    list_display = ['nome', 'slug']


class LoteEmLinha(admin.TabularInline):
    model = Lote
    extra = 0
    fields = ['numero', 'titulo', 'tipo', 'ano', 'fipe', 'lance_inicial', 'taxa']


@admin.register(Leilao)
class LeilaoAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'leiloeiro', 'nome', 'inicio']
    inlines = [LoteEmLinha]


admin.site.register(Favorito)
