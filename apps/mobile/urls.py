from django.urls import path

from . import views

app_name = 'mobile'

urlpatterns = [
    path('', views.my_shifts, name='my_shifts'),
    path('zlecenia/<int:pk>/', views.shift_detail, name='shift_detail'),
    path('zlecenia/<int:pk>/jestem/', views.melduje, name='melduje'),
    path('zlecenia/<int:pk>/raport/', views.raport, name='raport'),
    path('zlecenia/<int:pk>/wiadomosc/', views.wiadomosc, name='wiadomosc'),
    path('zlecenia/<int:pk>/<str:akcja>/', views.odpowiedz, name='odpowiedz'),
    path('zespol/', views.my_team, name='my_team'),
    path('dostepnosc/', views.availability, name='availability'),
    path('dostepnosc/nowa/', views.dostepnosc_formularz, name='dostepnosc_nowa'),
    path('dostepnosc/<int:pk>/zmien/', views.dostepnosc_formularz, name='dostepnosc_zmien'),
    path('dostepnosc/<int:pk>/usun/', views.dostepnosc_usun, name='dostepnosc_usun'),
]
