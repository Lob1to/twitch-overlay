"""Configuración por variables de entorno (o archivo .env)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from streamkit.shared.infrastructure.origin import host_of

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    static_dir: Path
    admin_token: str
    overlay_key: str
    base_url: str
    twitch_client_id: str
    twitch_client_secret: str
    twitch_redirect_uri: str
    twitch_eventsub_url: str
    twitch_api_url: str
    twitch_auth_url: str
    django_admin_user: str
    django_admin_password: str
    seed_demo: bool
    log_level: str
    allowed_hosts: frozenset[str] = frozenset()   # hosts desde los que se acepta el panel (ver shared/infrastructure/origin.py)

    @property
    def twitch_configured(self) -> bool:
        return bool(self.twitch_client_id and self.twitch_client_secret)

    @property
    def is_local(self) -> bool:
        return host_of(self.base_url).split(":")[0] in {"localhost", "127.0.0.1", "[::1]", ""}

    @property
    def db_path(self) -> Path:
        return self.data_dir / "db.sqlite3"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"


def _bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache
def get_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    env = os.environ.get
    base_url = env("BASE_URL", "http://localhost:8000").rstrip("/")
    data_dir = Path(env("STREAMKIT_DATA_DIR", str(ROOT / "data"))).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    extra_hosts = {host_of(x) for x in env("ALLOWED_ORIGINS", "").split(",")}
    allowed_hosts = frozenset(h for h in {host_of(base_url), *extra_hosts} if h)
    return Settings(
        data_dir=data_dir,
        static_dir=ROOT / "static",
        admin_token=env("ADMIN_TOKEN", ""),
        overlay_key=env("OVERLAY_KEY", ""),
        base_url=base_url,
        twitch_client_id=env("TWITCH_CLIENT_ID", ""),
        twitch_client_secret=env("TWITCH_CLIENT_SECRET", ""),
        twitch_redirect_uri=env("TWITCH_REDIRECT_URI", f"{base_url}/auth/twitch/callback"),
        twitch_eventsub_url=env("TWITCH_EVENTSUB_URL", "wss://eventsub.wss.twitch.tv/ws"),
        twitch_api_url=env("TWITCH_API_URL", "https://api.twitch.tv/helix"),
        twitch_auth_url=env("TWITCH_AUTH_URL", "https://id.twitch.tv/oauth2"),
        django_admin_user=env("DJANGO_ADMIN_USER", ""),
        django_admin_password=env("DJANGO_ADMIN_PASSWORD", ""),
        seed_demo=_bool(env("SEED_DEMO", "true")),
        log_level=env("LOG_LEVEL", "INFO").upper(),
        allowed_hosts=allowed_hosts,
    )
