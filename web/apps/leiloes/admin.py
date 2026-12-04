from django.contrib import admin

from .models import Leilao, Leiloeiro, Lote


@admin.register(Leiloeiro)
class LeiloeiroAdmin(admin.ModelAdmin):
    list_display = ('nome', 'slug', 'site')
    prepopulated_fields = {'slug': ('nome',)}


class LoteInline(admin.TabularInline):
    model = Lote
    fields = ('numero', 'titulo', 'ano_modelo', 'taxa', 'fipe', 'fipe_incerta')
    raw_id_fields = ('fipe',)
    extra = 0
    show_change_link = True


@admin.register(Leilao)
class LeilaoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'leiloeiro', 'data', 'codigo')
    list_filter = ('leiloeiro',)
    search_fields = ('nome', 'codigo')
    inlines = [LoteInline]


@admin.register(Lote)
class LoteAdmin(admin.ModelAdmin):
    list_display = ('numero', 'titulo', 'ano_modelo', 'leilao', 'taxa', 'fipe')
    list_filter = ('leilao__leiloeiro', 'fipe_incerta')
    search_fields = ('titulo',)
    raw_id_fields = ('fipe',)
