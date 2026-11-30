from django.urls import path

from . import views

RZECZY = 'organizatorzy|kontakty|zespoly|osoby|umiejetnosci|sprzet'

urlpatterns = [
    path('wydarzenia/', views.wydarzenia, name='wydarzenia'),
    path('wydarzenia/nowe/', views.wydarzenie_dodaj, name='wydarzenie_dodaj'),
    path('wydarzenia/<int:pk>/', views.wydarzenie, name='wydarzenie'),
    path('wydarzenia/<int:pk>/zmien/', views.wydarzenie_zmien, name='wydarzenie_zmien'),
    path('wydarzenia/<int:pk>/usun/', views.wydarzenie_usun, name='wydarzenie_usun'),
    path('wydarzenia/<int:pk>/zaproponuj/', views.wydarzenie_zaproponuj, name='wydarzenie_zaproponuj'),
    path('wydarzenia/<int:pk>/sprzet/', views.wydarzenie_sprzet, name='wydarzenie_sprzet'),
    path('wydarzenia/<int:pk>/wiadomosc/', views.wydarzenie_wiadomosc, name='wydarzenie_wiadomosc'),
    path('przydzialy/<int:pk>/<str:akcja>/', views.przydzial_akcja, name='przydzial_akcja'),
    path('kontakty/<int:pk>/link/', views.kontakt_link, name='kontakt_link'),
    path('kalendarz/', views.kalendarz, name='kalendarz'),
    path('tablica/', views.tablica, name='tablica'),
    path('rozliczenia/faktury/', views.faktury, name='faktury'),
    path('rozliczenia/faktury/<int:pk>/<str:akcja>/', views.faktura_akcja, name='faktura_akcja'),
    path('rozliczenia/wyplaty/', views.wyplaty, name='wyplaty'),
    path('rozliczenia/wyplaty/<int:pk>/<str:akcja>/', views.wyplata_akcja, name='wyplata_akcja'),
]
for rzecz in ('faktury', 'wyplaty', 'zapytania'):  # listy własne; tu dodaj / zmień / usuń
    urlpatterns += [
        path(f'{rzecz}/nowy/', views.dodaj, {'rzecz': rzecz}, name=f'{rzecz}_dodaj'),
        path(f'{rzecz}/<int:pk>/zmien/', views.zmien, {'rzecz': rzecz}, name=f'{rzecz}_zmien'),
        path(f'{rzecz}/<int:pk>/usun/', views.usun, {'rzecz': rzecz}, name=f'{rzecz}_usun'),
    ]
for rzecz in RZECZY.split('|'):
    urlpatterns += [
        path(f'{rzecz}/', views.lista, {'rzecz': rzecz}, name=f'{rzecz}_lista'),
        path(f'{rzecz}/nowy/', views.dodaj, {'rzecz': rzecz}, name=f'{rzecz}_dodaj'),
        path(f'{rzecz}/<int:pk>/zmien/', views.zmien, {'rzecz': rzecz}, name=f'{rzecz}_zmien'),
        path(f'{rzecz}/<int:pk>/usun/', views.usun, {'rzecz': rzecz}, name=f'{rzecz}_usun'),
    ]
