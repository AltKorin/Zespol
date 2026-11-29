from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('logowanie/', views.logowanie, name='login'),
    path('wyloguj/', auth_views.LogoutView.as_view(), name='logout'),
    path('demo/<str:kto>/', views.demo_wejdz, name='demo_wejdz'),
]
