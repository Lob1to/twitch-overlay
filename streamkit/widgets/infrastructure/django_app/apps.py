from django.apps import AppConfig


class WidgetsStoreConfig(AppConfig):
    name = "streamkit.widgets.infrastructure.django_app"
    label = "widgets_store"
    verbose_name = "Widgets"
    default_auto_field = "django.db.models.AutoField"
