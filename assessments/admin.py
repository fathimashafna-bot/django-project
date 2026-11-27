from django.contrib import admin

from .models import Assessment


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "age", "country_code", "estimate_mode")
    list_filter = ("estimate_mode", "country_code", "created_at")
    search_fields = ("country_code",)
    readonly_fields = ("session_key", "created_at")
