from __future__ import annotations

from streamkit.assets.application.storage import AssetStorage
from streamkit.assets.presentation.router import build_router


def setup(c) -> None:
    s = c.settings
    storage = AssetStorage(s.uploads_dir, s.static_dir / "icons")
    c.provide("assets.storage", storage)
    c.routers.append(build_router(storage, s.admin_token, s.allowed_hosts))
