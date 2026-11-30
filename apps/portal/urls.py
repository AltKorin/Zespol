from django.urls import path

from . import views

app_name = 'portal'
urlpatterns = [
    path('', views.sezon, name='sezon'),
    path('logowanie/', views.logowanie, name='logowanie'),
    path('wejdz/<str:token>/', views.wejdz, name='wejdz'),
    path('wyloguj/', views.wyloguj, name='wyloguj'),
    path('wydarzenia/<int:pk>/', views.wydarzenie, name='wydarzenie'),
    path('zamow/', views.zamow, name='zamow'),
]
