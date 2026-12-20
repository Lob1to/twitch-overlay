from django.db import models


class TwitchAccountRecord(models.Model):
    """La cuenta de Twitch conectada. Los tokens se guardan tal cual en la base local (SQLite)."""

    user_id = models.CharField(primary_key=True, max_length=40)
    login = models.CharField(max_length=60)
    access_token = models.TextField()
    refresh_token = models.TextField()
    expires_at = models.DateTimeField()
    scopes = models.TextField(blank=True, default="")   # separados por espacio
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.login
