from django.contrib import admin

from .models import DesignRecord


@admin.register(DesignRecord)
class DesignRecordAdmin(admin.ModelAdmin):
    list_display = ("name", "id", "updated_at")
    search_fields = ("name", "id")
