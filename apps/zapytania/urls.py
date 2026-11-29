from django.urls import path

from . import api, views

urlpatterns = [
    path('api/zapytania/', api.zapytania, name='api_zapytania'),
    path('zapytania/', views.lista, name='zapytania'),
    path('zapytania/<int:pk>/usun/', views.usun, name='zapytanie_usun'),
    path('zapytania/<int:pk>/<str:akcja>/', views.akcja, name='zapytanie_akcja'),
]
