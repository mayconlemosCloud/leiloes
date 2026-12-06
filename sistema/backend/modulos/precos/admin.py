from django.contrib import admin

from .models import PrecoRevenda


@admin.register(PrecoRevenda)
class PrecoRevendaAdmin(admin.ModelAdmin):
    list_display = ['lote', 'venda_rapida', 'sem_pressa', 'anuncios', 'fonte', 'atualizado_em']
