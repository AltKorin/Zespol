from django.urls import path

from . import views

app_name = 'events'

urlpatterns = [

    path('hx/assignments/<int:pk>/accept/', views.accept_assignment, name='accept_assignment'),
    path('hx/assignments/<int:pk>/decline/', views.decline_assignment, name='decline_assignment'),
    path('hx/events/<int:pk>/checkin/', views.checkin, name='checkin'),
    path('hx/events/<int:pk>/report/', views.submit_report, name='submit_report'),
    path('hx/events/<int:pk>/messages/', views.post_message, name='post_message'),
]
