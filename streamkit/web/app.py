"""Fábrica de la aplicación: FastAPI (HTTP + WebSocket) con Django montado en /db."""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from starlette.staticfiles import StaticFiles

from streamkit.realtime.debug_tap import DebugTap
from streamkit.realtime.router import build_router as build_ws_router
from streamkit.web import ui_modules
from streamkit.web.config import get_settings
from streamkit.web.container import Container
from streamkit.web.seed import seed_demo

log = logging.getLogger("streamkit.app")

CSP_MEDIA = "default-src 'none'; img-src 'self'; media-src 'self'; style-src 'unsafe-inline'; sandbox"


class NoCacheStatic(StaticFiles):
    """Los archivos del overlay cambian mucho al desarrollar; OBS no debe quedarse con versiones viejas."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


class SandboxedMedia(StaticFiles):
    """Archivos subidos por el usuario: se sirven aislados (un SVG subido no puede ejecutar scripts)."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Content-Security-Policy"] = CSP_MEDIA
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


def configure_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "streamkit.web.django_settings")
    import django

    django.setup()


def _migrate_and_admin_user(settings) -> None:
    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=0)
    if settings.django_admin_user and settings.django_admin_password:
        from django.contrib.auth import get_user_model

        User = get_user_model()
        if not User.objects.filter(username=settings.django_admin_user).exists():
            User.objects.create_superuser(settings.django_admin_user, "", settings.django_admin_password)
            log.info("superusuario de Django creado: %s", settings.django_admin_user)


def _register_platform(c: Container) -> DebugTap:
    """Piezas transversales: registro de depuración y metadatos para el panel admin."""
    tap = DebugTap(c.bus, c.hub)

    async def meta() -> dict:
        return {"overlay_key": c.settings.overlay_key, "stage": {"width": 1920, "height": 1080}}

    c.snapshots.register("meta", meta, channels=("admin",))
    c.snapshots.register("event_log", tap.snapshot, channels=("admin",))
    return tap


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    configure_django()

    container = Container(settings)
    container.load_modules()
    _register_platform(container)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await asyncio.to_thread(_migrate_and_admin_user, settings)
        await container.startup()
        if settings.seed_demo:
            await seed_demo(container)
        if not settings.admin_token and not settings.is_local:
            log.warning("ADMIN_TOKEN está vacío y BASE_URL (%s) no es local: cualquiera que llegue al servidor "
                        "podría controlar el overlay. Define ADMIN_TOKEN en .env.", settings.base_url)
        log.info("listo: panel en %s/admin · overlay en %s/overlay (BASE_URL)", settings.base_url, settings.base_url)
        yield
        await container.shutdown()

    app = FastAPI(title="Twitch Overlay Studio", lifespan=lifespan)
    app.state.container = container

    app.include_router(build_ws_router(container.hub, container.commands, container.snapshots,
                                       admin_token=settings.admin_token, overlay_key=settings.overlay_key,
                                       allowed_hosts=settings.allowed_hosts))
    app.include_router(ui_modules.build_router(settings.static_dir))
    for router in container.routers:
        app.include_router(router)

    @app.get("/api/health")
    async def health() -> dict:
        return {"ok": True, "connections": container.hub.counts(), "commands": container.commands.names()}

    @app.get("/", include_in_schema=False)
    async def root():
        return RedirectResponse("/admin")

    @app.get("/admin", include_in_schema=False)
    async def admin_page():
        return FileResponse(settings.static_dir / "admin.html", headers={"Cache-Control": "no-cache"})

    @app.get("/admin/designs", include_in_schema=False)
    async def designs_page():
        return FileResponse(settings.static_dir / "designs.html", headers={"Cache-Control": "no-cache"})

    @app.get("/overlay", include_in_schema=False)
    async def overlay_page():
        return FileResponse(settings.static_dir / "overlay.html", headers={"Cache-Control": "no-cache"})

    import django.contrib.admin as dj_admin
    from django.core.asgi import get_asgi_application

    app.mount("/static", NoCacheStatic(directory=settings.static_dir), name="static")
    app.mount("/media", SandboxedMedia(directory=settings.uploads_dir), name="media")
    app.mount("/db-static", StaticFiles(directory=Path(dj_admin.__file__).parent / "static"), name="db-static")
    app.mount("/db", get_asgi_application(), name="django")
    return app
