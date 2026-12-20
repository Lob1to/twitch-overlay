"""HTTP del contexto Twitch: inicio y callback del OAuth (son redirecciones del navegador, no WebSocket)."""
from __future__ import annotations

import logging
from html import escape

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse, RedirectResponse

from streamkit.shared.domain.errors import DomainError
from streamkit.shared.infrastructure.http_auth import admin_guard
from streamkit.twitch.application.connection import TwitchConnection
from streamkit.twitch.application.oauth import TwitchOAuth
from streamkit.twitch.application.status_tracker import StatusTracker

log = logging.getLogger("streamkit.twitch.http")


def _page(title: str, body: str, code: int = 200) -> HTMLResponse:
    html = (f"<!doctype html><meta charset=utf-8><title>{escape(title)}</title>"
            "<body style='font:16px system-ui;max-width:34em;margin:4em auto;padding:0 1em'>"
            f"<h2>{escape(title)}</h2><p>{body}</p><p><a href='/admin'>Volver al panel</a></p>")
    return HTMLResponse(html, status_code=code)


def build_router(oauth: TwitchOAuth, connection: TwitchConnection, status: StatusTracker, admin_token: str,
                 allowed_hosts: frozenset[str] = frozenset()) -> APIRouter:
    router = APIRouter()
    guard = Depends(admin_guard(admin_token, allowed_hosts))

    @router.get("/auth/twitch/login", dependencies=[guard], include_in_schema=False)
    async def login():
        if not status.current.configured:
            return _page("Twitch no está configurado",
                         "Falta <code>TWITCH_CLIENT_ID</code> y <code>TWITCH_CLIENT_SECRET</code> en el archivo "
                         "<code>.env</code>. Mira el README, sección «Conectar con Twitch».", 503)
        return RedirectResponse(oauth.start())

    @router.get("/auth/twitch/callback", include_in_schema=False)
    async def callback(code: str | None = Query(None), state: str | None = Query(None),
                       error: str | None = Query(None), error_description: str | None = Query(None)):
        if error or not code or not state:
            return _page("Twitch no autorizó la conexión", escape(error_description or error or "Faltan parámetros"), 400)
        try:
            account = await oauth.complete(code, state)
        except DomainError as exc:
            log.warning("callback rechazado: %s", exc.message)
            return _page("No se pudo conectar con Twitch", escape(exc.message), 400)
        log.info("cuenta autorizada: %s", account.login)
        await connection.restart()
        return RedirectResponse("/admin")

    @router.get("/api/twitch/status", dependencies=[guard])
    async def get_status() -> dict:
        return status.current.to_dict()

    return router
