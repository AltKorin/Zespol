from django.urls import path

from . import views

app_name = 'billing'

urlpatterns = [
    path('faktury/', views.invoice_list, name='invoice_list'),
    path('wyplaty/', views.payout_list, name='payout_list'),

    path('hx/invoices/<int:pk>/issue/', views.issue_invoice, name='issue_invoice'),
    path('hx/invoices/<int:pk>/remind/', views.remind_invoice, name='remind_invoice'),
    path('hx/payouts/<int:pk>/approve/', views.approve_payout, name='approve_payout'),
]
