"""Un Twitch de mentira: servidor EventSub (WebSocket) + API HTTP (OAuth y suscripciones)."""
from __future__ import annotations

import asyncio
import json
import uuid

import httpx
import websockets


class FakeTwitch:
    def __init__(self, *, scopes=("bits:read", "channel:read:subscriptions", "moderator:read:followers")):
        self.scopes = scopes
        self.subscriptions: list[dict] = []        # cuerpos recibidos en POST /eventsub/subscriptions
        self.token_calls: list[dict] = []
        self.reject_next_subscribe_with_401 = 0
        self.refresh_fails = False
        self.sockets: set = set()
        self.connections = 0
        self.session_id = "sess-1"
        self.keepalive = 10
        self._server = None
        self.valid_access = "access-1"

    # ---- websocket ----
    async def start(self) -> str:
        self._server = await websockets.serve(self._handler, "127.0.0.1", 0)
        port = self._server.sockets[0].getsockname()[1]
        self.url = f"ws://127.0.0.1:{port}"
        return self.url

    async def stop(self) -> None:
        self._server.close()
        await self._server.wait_closed()

    async def _handler(self, ws):
        self.connections += 1
        self.sockets.add(ws)
        await ws.send(json.dumps(self._envelope("session_welcome", {"session": {
            "id": f"{self.session_id}-{self.connections}", "keepalive_timeout_seconds": self.keepalive,
            "reconnect_url": None}})))
        try:
            async for _ in ws:
                pass
        finally:
            self.sockets.discard(ws)

    @staticmethod
    def _envelope(kind: str, payload: dict, message_id: str | None = None) -> dict:
        return {"metadata": {"message_id": message_id or uuid.uuid4().hex, "message_type": kind}, "payload": payload}

    async def notify(self, sub_type: str, event: dict, message_id: str | None = None) -> None:
        msg = self._envelope("notification", {"subscription": {"type": sub_type}, "event": event}, message_id)
        for ws in list(self.sockets):
            await ws.send(json.dumps(msg))

    async def ask_reconnect(self) -> None:
        msg = self._envelope("session_reconnect", {"session": {"id": "x", "reconnect_url": self.url}})
        for ws in list(self.sockets):
            await ws.send(json.dumps(msg))

    async def revoke(self, sub_type: str, status: str) -> None:
        msg = self._envelope("revocation", {"subscription": {"type": sub_type, "status": status}})
        for ws in list(self.sockets):
            await ws.send(json.dumps(msg))

    async def drop_all(self) -> None:
        for ws in list(self.sockets):
            await ws.close()

    # ---- http ----
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._http)

    def _http(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/token"):
            form = dict(x.split("=", 1) for x in request.content.decode().split("&"))
            self.token_calls.append(form)
            if form["grant_type"] == "refresh_token":
                if self.refresh_fails:
                    return httpx.Response(400, json={"message": "Invalid refresh token"})
                self.valid_access = "access-2"
                return httpx.Response(200, json={"access_token": "access-2", "refresh_token": "refresh-2",
                                                 "expires_in": 3600, "scope": list(self.scopes)})
            return httpx.Response(200, json={"access_token": "access-1", "refresh_token": "refresh-1",
                                             "expires_in": 3600, "scope": list(self.scopes)})
        if path.endswith("/validate"):
            return httpx.Response(200, json={"user_id": "123", "login": "streamer", "scopes": list(self.scopes)})
        if path.endswith("/eventsub/subscriptions"):
            if request.headers["authorization"] != f"Bearer {self.valid_access}" or self.reject_next_subscribe_with_401:
                self.reject_next_subscribe_with_401 = max(0, self.reject_next_subscribe_with_401 - 1)
                return httpx.Response(401, json={"message": "Invalid OAuth token"})
            self.subscriptions.append(json.loads(request.content))
            return httpx.Response(202, json={"data": [{}]})
        return httpx.Response(404)


async def wait_until(predicate, timeout: float = 3.0) -> None:
    """Espera (sin dormir de más) a que se cumpla una condición."""
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while loop.time() < end:
        if predicate():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("la condición no se cumplió a tiempo")
