from django.contrib import admin

from .models import ActivityLog, Message, Notification


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('event', 'author', 'audience', 'created_at')
    list_filter = ('audience',)
    autocomplete_fields = ('event', 'author')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'kind', 'channel', 'sent_at', 'delivered')
    list_filter = ('kind', 'channel', 'delivered')
    readonly_fields = ('sent_at',)


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('actor', 'verb', 'event', 'created_at')
    readonly_fields = ('created_at',)
