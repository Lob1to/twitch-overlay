from django.contrib import admin

from .models import WidgetRecord


@admin.register(WidgetRecord)
class WidgetRecordAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "x", "y", "scale", "visible", "updated_at")
    list_filter = ("type", "visible")
    search_fields = ("name", "id")
