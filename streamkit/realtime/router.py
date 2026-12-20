"""Endpoints WebSocket: /ws/overlay (solo lectura, OBS) y /ws/admin (lectura + comandos)."""
from __future__ import annotations

import json
import logging
import secrets

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from streamkit.realtime.commands import CommandRegistry
from streamkit.realtime.hub import ConnectionHub
from streamkit.realtime.protocol import ADMIN, OVERLAY, message
from streamkit.realtime.snapshot import SnapshotRegistry
from streamkit.shared.domain.errors import DomainError
from streamkit.shared.infrastructure.origin import origin_allowed

log = logging.getLogger("streamkit.ws")

# Códigos de cierre propios. Se cierra DESPUÉS de aceptar: si se rechaza antes del handshake el
# navegador solo ve 1006 y no puede distinguir "token incorrecto" de "servidor caído".
UNAUTHORIZED = 4401
FORBIDDEN_ORIGIN = 4403


def _same(expected: str, given: str | None) -> bool:
    return not expected or secrets.compare_digest(expected, given or "")


def build_router(
    hub: ConnectionHub,
    commands: CommandRegistry,
    snapshots: SnapshotRegistry,
    *,
    admin_token: str,
    overlay_key: str,
    allowed_hosts: frozenset[str] = frozenset(),
) -> APIRouter:
    router = APIRouter()

    async def _reject(ws: WebSocket, code: int, reason: str) -> None:
        await ws.accept()
        await ws.close(code=code, reason=reason)

    async def _serve(ws: WebSocket, channel: str) -> None:
        await ws.accept()
        conn = hub.add(ws, channel)
        try:
            await hub.send(conn, message("state.snapshot", await snapshots.build(channel)))
            while True:
                raw = await ws.receive_text()
                try:
                    data = json.loads(raw)
                    name = data["type"]
                except (ValueError, KeyError, TypeError):
                    await hub.send(conn, message("error", {"code": "bad_message", "message": "JSON inválido"}))
                    continue
                req_id = data.get("id")
                if name == "ping":
                    await hub.send(conn, message("pong", None, id=req_id))
                    continue
                try:
                    result = await commands.dispatch(channel, name, data.get("payload") or {})
                    if req_id is not None:
                        await hub.send(conn, message("ack", result, id=req_id))
                except DomainError as exc:
                    log.info("comando %s rechazado: %s", name, exc.message)
                    await hub.send(conn, message("error", {"code": exc.code, "message": exc.message}, id=req_id))
                except Exception:  # noqa: BLE001
                    log.exception("comando %s falló", name)
                    await hub.send(conn, message("error", {"code": "internal", "message": "Error interno"}, id=req_id))
        except WebSocketDisconnect:
            pass
        finally:
            hub.remove(conn)

    @router.websocket("/ws/overlay")
    async def overlay_ws(ws: WebSocket, key: str | None = None) -> None:
        if not _same(overlay_key, key):
            log.warning("overlay rechazado: clave incorrecta")
            await _reject(ws, UNAUTHORIZED, "clave de overlay incorrecta")
            return
        await _serve(ws, OVERLAY)

    @router.websocket("/ws/admin")
    async def admin_ws(ws: WebSocket, token: str | None = None) -> None:
        origin = ws.headers.get("origin")
        if not origin_allowed(origin, ws.headers.get("host"), allowed_hosts):
            log.warning("admin rechazado: origen no permitido (%s)", origin)
            await _reject(ws, FORBIDDEN_ORIGIN, "origen no permitido")
            return
        if not _same(admin_token, token):
            log.warning("admin rechazado: token incorrecto")
            await _reject(ws, UNAUTHORIZED, "token de admin incorrecto")
            return
        await _serve(ws, ADMIN)

    return router
