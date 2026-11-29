from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Invoice, Payout, PayoutLine


@admin.register(Invoice)
class InvoiceAdmin(SimpleHistoryAdmin):
    list_display = ('number', 'organizer', 'amount_net', 'status', 'due_date')
    list_filter = ('status',)
    search_fields = ('number', 'organizer__name')
    autocomplete_fields = ('organizer',)
    filter_horizontal = ('events',)


class PayoutLineInline(admin.TabularInline):
    model = PayoutLine
    extra = 0
    autocomplete_fields = ('assignment',)


@admin.register(Payout)
class PayoutAdmin(SimpleHistoryAdmin):
    list_display = ('period_month', 'team', 'animator', 'amount', 'status')
    list_filter = ('status',)
    inlines = [PayoutLineInline]
