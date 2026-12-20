"""Protocolo WebSocket: todo mensaje es JSON `{type, payload?, id?}`.

Servidor -> cliente:  state.snapshot, widget.*, goal.*, alert.play, debug.event, twitch.status, ack, error
Cliente (admin) -> servidor: cualquier comando registrado en CommandRegistry (widget.move, goal.update, ...)
"""
from __future__ import annotations

from typing import Any

OVERLAY = "overlay"
ADMIN = "admin"
ALL_CHANNELS = (OVERLAY, ADMIN)


def message(type_: str, payload: Any = None, *, id: str | None = None) -> dict[str, Any]:
    msg: dict[str, Any] = {"type": type_, "payload": payload}
    if id is not None:
        msg["id"] = id
    return msg
