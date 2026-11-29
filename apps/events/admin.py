from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Assignment, CheckIn, Equipment, EquipmentBooking, Event, EventReport


class AssignmentInline(admin.TabularInline):
    model = Assignment
    extra = 0
    readonly_fields = ('start', 'end', 'proposed_at')
    autocomplete_fields = ('team', 'animator')


@admin.register(Event)
class EventAdmin(SimpleHistoryAdmin):
    list_display = ('title', 'organizer', 'start', 'end', 'status', 'staffed_count', 'required_animators')
    list_filter = ('status', 'kind')
    search_fields = ('title', 'organizer__name', 'city')
    autocomplete_fields = ('organizer',)
    inlines = [AssignmentInline]


@admin.register(Assignment)
class AssignmentAdmin(SimpleHistoryAdmin):
    list_display = ('event', 'team', 'animator', 'status', 'respond_by')
    list_filter = ('status', 'is_support')
    search_fields = ('event__title', 'team__name', 'animator__username')
    autocomplete_fields = ('event', 'team', 'animator')


@admin.register(EventReport)
class EventReportAdmin(admin.ModelAdmin):
    list_display = ('event', 'author', 'due_at', 'submitted_at')
    autocomplete_fields = ('event', 'author')


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'total_qty')


admin.site.register(CheckIn)
admin.site.register(EquipmentBooking)
