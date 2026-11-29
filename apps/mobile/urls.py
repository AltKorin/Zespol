from django.urls import path

from . import views

app_name = 'mobile'

urlpatterns = [
    path('', views.my_shifts, name='my_shifts'),
    path('zlecenia/<int:pk>/', views.shift_detail, name='shift_detail'),
    path('zespol/', views.my_team, name='my_team'),
    path('dostepnosc/', views.availability, name='availability'),
]
