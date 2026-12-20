"""Conexiones WebSocket activas, agrupadas por canal (overlay / admin)."""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Iterable

from fastapi import WebSocket

from streamkit.realtime.protocol import ALL_CHANNELS
from streamkit.shared.domain.ids import new_id

log = logging.getLogger("streamkit.hub")

SEND_TIMEOUT_S = 3.0   # un cliente que no lee (pestaña congelada) se descarta en vez de bloquear los eventos


@dataclass(eq=False)
class Connection:
    ws: WebSocket
    channel: str
    id: str = field(default_factory=new_id)


class ConnectionHub:
    def __init__(self) -> None:
        self._connections: set[Connection] = set()

    def add(self, ws: WebSocket, channel: str) -> Connection:
        conn = Connection(ws=ws, channel=channel)
        self._connections.add(conn)
        log.info("ws conectado: %s (%s) total=%d", conn.id, channel, len(self._connections))
        return conn

    def remove(self, conn: Connection) -> None:
        self._connections.discard(conn)
        log.info("ws desconectado: %s (%s) total=%d", conn.id, conn.channel, len(self._connections))

    def counts(self) -> dict[str, int]:
        return {c: sum(1 for x in self._connections if x.channel == c) for c in ALL_CHANNELS}

    async def _deliver(self, conn: Connection, data: str) -> None:
        try:
            await asyncio.wait_for(conn.ws.send_text(data), timeout=SEND_TIMEOUT_S)
        except asyncio.TimeoutError:
            log.warning("ws %s (%s) no responde: se descarta", conn.id, conn.channel)
            self._connections.discard(conn)
        except Exception:  # noqa: BLE001 - conexión muerta
            self._connections.discard(conn)

    async def send(self, conn: Connection, msg: dict[str, Any]) -> None:
        await self._deliver(conn, json.dumps(msg, default=str))

    async def broadcast(self, msg: dict[str, Any], channels: Iterable[str] = ALL_CHANNELS) -> None:
        wanted = set(channels)
        targets = [c for c in self._connections if c.channel in wanted]
        if not targets:
            return
        data = json.dumps(msg, default=str)
        await asyncio.gather(*(self._deliver(c, data) for c in targets))
