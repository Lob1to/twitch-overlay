from django.apps import AppConfig


class TwitchStoreConfig(AppConfig):
    name = "streamkit.twitch.infrastructure.django_app"
    label = "twitch_store"
    verbose_name = "Twitch"
    default_auto_field = "django.db.models.AutoField"
