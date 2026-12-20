"""Settings mínimos de Django: se usa para el ORM (persistencia) y el admin de datos en /db/admin/."""
import os
import secrets

from streamkit.web.config import get_settings

_s = get_settings()


def _secret_key() -> str:
    if os.environ.get("DJANGO_SECRET_KEY"):
        return os.environ["DJANGO_SECRET_KEY"]
    path = _s.data_dir / "django-secret.key"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(50))
    return path.read_text().strip()


SECRET_KEY = _secret_key()
DEBUG = False
ALLOWED_HOSTS = ["*"]
FORCE_SCRIPT_NAME = "/db"          # Django vive montado bajo /db dentro de FastAPI
CSRF_TRUSTED_ORIGINS = [_s.base_url]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Una app de Django por contexto: el modelo ORM vive junto a su contexto, en infrastructure/.
    "streamkit.widgets.infrastructure.django_app.apps.WidgetsStoreConfig",
    "streamkit.designs.infrastructure.django_app.apps.DesignsStoreConfig",
    "streamkit.goals.infrastructure.django_app.apps.GoalsStoreConfig",
    "streamkit.twitch.infrastructure.django_app.apps.TwitchStoreConfig",
]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "streamkit.web.django_urls"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(_s.db_path),
                         "OPTIONS": {"timeout": 20}}}

STATIC_URL = "/db-static/"
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "es"
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
