"""Registro de depuración: cada evento de dominio llega al panel admin como `debug.event`."""
from __future__ import annotations

import dataclasses
import json
from collections import deque
from typing import Any

from streamkit.realtime.hub import ConnectionHub
from streamkit.realtime.protocol import ADMIN, message
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.events import DomainEvent


def _short(value: Any, limit: int = 140) -> Any:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        ident = getattr(value, "id", None)
        label = type(value).__name__ + (f"#{ident}" if ident else "")
        extra = {f.name: getattr(value, f.name) for f in dataclasses.fields(value) if f.name in ("kind", "user", "amount", "current", "target", "x", "y")}
        text = label + (" " + json.dumps(extra, default=str, ensure_ascii=False) if extra else "")
    elif isinstance(value, (dict, list, tuple)):
        text = json.dumps(value, default=str, ensure_ascii=False)
    else:
        text = str(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def describe(event: DomainEvent) -> dict[str, Any]:
    data = {f.name: _short(getattr(event, f.name)) for f in dataclasses.fields(event) if f.name != "occurred_at"}
    return {"name": event.name, "at": event.occurred_at.isoformat(timespec="milliseconds"), "data": data}


class DebugTap:
    def __init__(self, bus: EventBus, hub: ConnectionHub, size: int = 150) -> None:
        self._hub = hub
        self.recent: deque[dict[str, Any]] = deque(maxlen=size)
        bus.subscribe_all(self._on_event)

    async def _on_event(self, event: DomainEvent) -> None:
        entry = describe(event)
        self.recent.append(entry)
        await self._hub.broadcast(message("debug.event", entry), (ADMIN,))

    async def snapshot(self) -> list[dict[str, Any]]:
        return list(self.recent)
