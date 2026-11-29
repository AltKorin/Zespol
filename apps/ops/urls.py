from django.urls import path

from . import views

app_name = 'ops'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('kalendarz/', views.calendar_month, name='calendar_month'),
    path('tablica/', views.board_kanban, name='board_kanban'),
    path('tablica/os/', views.board_timeline, name='board_timeline'),

    path('hx/dashboard/attention/', views.attention_list, name='attention_list'),
    path('hx/events/<int:pk>/assign/', views.assign_team, name='assign_team'),
    path('hx/events/<int:pk>/unassign/<int:aid>/', views.unassign, name='unassign'),
]
