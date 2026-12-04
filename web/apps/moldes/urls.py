from django.urls import path

from . import views

urlpatterns = [
    path('api/moldes/<slug:slug>/', views.molde, name='molde'),
    path('teste/ocr/', views.teste_ocr, name='teste_ocr'),
    path('teste/quadros/<str:nome>.png', views.quadro_teste, name='quadro_teste'),
]
