"""Utilidades para probar el flujo por WebSocket como lo haría el panel admin y el overlay."""
from __future__ import annotations

import itertools
from typing import Any, Callable

_ids = itertools.count(1)


class Session:
    """Una conexión WebSocket de prueba: manda comandos y espera mensajes concretos."""

    def __init__(self, ws) -> None:
        self.ws = ws
        self.snapshot: dict[str, Any] = ws.receive_json()["payload"]   # lo primero que llega siempre
        self.seen: list[dict[str, Any]] = []

    def call(self, type_: str, payload: dict | None = None) -> dict[str, Any]:
        """Envía un comando y devuelve el `ack`; si el servidor responde `error`, lo devuelve como {'error': {...}}."""
        req_id = str(next(_ids))
        self.ws.send_json({"type": type_, "payload": payload or {}, "id": req_id})
        while True:
            msg = self.ws.receive_json()
            if msg.get("id") == req_id:
                return msg["payload"] if msg["type"] == "ack" else {"error": msg["payload"]}
            self.seen.append(msg)

    def wait(self, type_: str, where: Callable[[dict], bool] = lambda p: True, limit: int = 60) -> dict[str, Any]:
        """Espera (hasta `limit` mensajes) un mensaje de ese tipo que cumpla la condición y devuelve su payload."""
        for msg in list(self.seen):
            if msg["type"] == type_ and where(msg["payload"]):
                self.seen.remove(msg)
                return msg["payload"]
        for _ in range(limit):
            msg = self.ws.receive_json()
            if msg["type"] == type_ and where(msg["payload"]):
                return msg["payload"]
            self.seen.append(msg)
        raise AssertionError(f"no llegó '{type_}' tras {limit} mensajes; vistos: {[m['type'] for m in self.seen[-10:]]}")

    def drain(self, until_type: str, where: Callable[[dict], bool] = lambda p: True, limit: int = 60) -> list[dict]:
        """Devuelve TODOS los mensajes recibidos hasta que llegue el de `until_type` (incluido)."""
        out: list[dict] = []
        for _ in range(limit):
            msg = self.ws.receive_json()
            out.append(msg)
            if msg["type"] == until_type and where(msg["payload"]):
                return out
        raise AssertionError(f"no llegó '{until_type}'")
