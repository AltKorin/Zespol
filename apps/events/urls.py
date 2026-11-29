from django.urls import path

from . import views

app_name = 'events'

urlpatterns = [
    path('nowe/', views.create, name='create'),
    path('<int:pk>/', views.detail, name='detail'),

    path('hx/assignments/<int:pk>/accept/', views.accept_assignment, name='accept_assignment'),
    path('hx/assignments/<int:pk>/accept-staff/', views.accept_assignment_staff, name='accept_assignment_staff'),
    path('hx/assignments/<int:pk>/decline/', views.decline_assignment, name='decline_assignment'),
    path('hx/assignments/<int:pk>/remind/', views.remind_assignment, name='remind_assignment'),
    path('hx/events/<int:pk>/checkin/', views.checkin, name='checkin'),
    path('hx/events/<int:pk>/report/', views.submit_report, name='submit_report'),
    path('hx/events/<int:pk>/messages/', views.post_message, name='post_message'),
    path('hx/events/<int:pk>/assign/', views.assign, name='assign'),
    path('hx/events/<int:pk>/unassign/<int:aid>/', views.unassign_from_detail, name='unassign'),
]
