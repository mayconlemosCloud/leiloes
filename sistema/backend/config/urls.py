from django.conf import settings
from django.contrib import admin
from django.urls import path

from config.api import api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', api.urls),
]

if settings.DEBUG:
    from ferramentas.gravacoes import gravacoes

    urlpatterns.insert(0, path('api/local/gravacoes/', gravacoes))
    urlpatterns.insert(0, path('api/local/gravacoes/<int:codigo>/', gravacoes))
    from ferramentas.painel_local import painel, replay

    urlpatterns.insert(0, path('api/local/configuracoes/', painel))
    urlpatterns.insert(0, path('api/local/replay/', replay))
