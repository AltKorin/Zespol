from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Organizer


@admin.register(Organizer)
class OrganizerAdmin(SimpleHistoryAdmin):
    list_display = ('name', 'type', 'status', 'city', 'phone')
    list_filter = ('type', 'status')
    search_fields = ('name', 'tax_id', 'contact_person')
