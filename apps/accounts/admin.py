from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from simple_history.admin import SimpleHistoryAdmin

from .models import AnimatorProfile, LoginEvent, User


@admin.register(User)
class UserAdmin(BaseUserAdmin, SimpleHistoryAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Agencja animatorska', {'fields': ('role', 'phone', 'display_name', 'initials')}),
    )
    list_display = ('username', 'display_name', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')


@admin.register(AnimatorProfile)
class AnimatorProfileAdmin(SimpleHistoryAdmin):
    list_display = ('user', 'city', 'rating_avg', 'default_fee')
    search_fields = ('user__username', 'user__display_name')
    autocomplete_fields = ('user',)
    filter_horizontal = ('skills',)


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'username_attempted', 'user', 'ip_address', 'timestamp')
    list_filter = ('event_type',)
    search_fields = ('username_attempted', 'ip_address')
    readonly_fields = ('event_type', 'user', 'username_attempted', 'ip_address', 'user_agent', 'timestamp')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
