from django.contrib import admin

from .models import Molde


@admin.register(Molde)
class MoldeAdmin(admin.ModelAdmin):
    list_display = ('leiloeiro', 'versao', 'ativo', 'criado_em', 'observacao')
    list_filter = ('leiloeiro', 'ativo')
