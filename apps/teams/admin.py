from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Availability, Skill, Team, TeamMembership


class TeamMembershipInline(admin.TabularInline):
    model = TeamMembership
    extra = 1
    autocomplete_fields = ('animator',)


@admin.register(Team)
class TeamAdmin(SimpleHistoryAdmin):
    list_display = ('name', 'lead', 'base_city', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('skills',)
    inlines = [TeamMembershipInline]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ('animator', 'kind', 'start', 'end')
    list_filter = ('kind',)
    autocomplete_fields = ('animator',)
