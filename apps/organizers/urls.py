from django.urls import path

from . import views

app_name = 'organizers'

urlpatterns = [
    path('', views.organizer_list, name='organizer_list'),
    path('hx/<int:pk>/panel/', views.organizer_detail_panel, name='organizer_detail_panel'),
]
