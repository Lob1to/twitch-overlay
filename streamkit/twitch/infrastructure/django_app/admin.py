from django.contrib import admin

from .models import TwitchAccountRecord


@admin.register(TwitchAccountRecord)
class TwitchAccountRecordAdmin(admin.ModelAdmin):
    list_display = ("login", "user_id", "expires_at", "updated_at")
    exclude = ("access_token", "refresh_token")   # nunca mostrar los tokens en pantalla
