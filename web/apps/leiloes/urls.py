from django.urls import path

from . import api, views

urlpatterns = [
    path('api/leiloes/', api.leiloes, name='api_leiloes'),
    path('api/leiloes/<slug:leiloeiro>/<str:codigo>/', api.catalogo, name='api_catalogo'),
    path('ao-vivo/', views.ao_vivo, name='ao_vivo'),
    path('teste/video.mp4', views.video_teste, name='video_teste'),
]
