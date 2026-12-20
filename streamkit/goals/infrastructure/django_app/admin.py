from django.contrib import admin

from .models import GoalRecord


@admin.register(GoalRecord)
class GoalRecordAdmin(admin.ModelAdmin):
    list_display = ("name", "metric", "current", "target", "updated_at")
    list_filter = ("metric",)
