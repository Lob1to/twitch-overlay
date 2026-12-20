from django.apps import AppConfig


class GoalsStoreConfig(AppConfig):
    name = "streamkit.goals.infrastructure.django_app"
    label = "goals_store"
    verbose_name = "Metas"
    default_auto_field = "django.db.models.AutoField"
