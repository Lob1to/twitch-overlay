"""Una sesión de EventSub por WebSocket: conectar, suscribirse y traducir notificaciones.

Protocolo (resumen): al conectar Twitch envía `session_welcome` con el id de sesión; hay 10 s para
crear las suscripciones. Después llegan `session_keepalive`, `notification`, `session_reconnect`
(hay que abrir otro socket en la URL indicada) y `revocation`.
"""
from __future__ import annotations

import asyncio
import json
import logging
from contextlib import AsyncExitStack
from typing import Any, Awaitable, Callable

import websockets
from websockets.exceptions import WebSocketException

from streamkit.stream_events.application.ingest_stream_event import IngestStreamEvent
from streamkit.stream_events.domain.stream_event import StreamEvent
from streamkit.twitch.application.ports import TwitchGateway
from streamkit.twitch.application.status_tracker import StatusTracker
from streamkit.twitch.application.tokens import AccountTokens
from streamkit.twitch.domain import status as st
from streamkit.twitch.domain.catalog import SPECS, EventSubSpec
from streamkit.twitch.domain.errors import ConnectionLost, TwitchApiError, TwitchAuthError

log = logging.getLogger("streamkit.twitch.eventsub")

KEEPALIVE_GRACE_S = 10
WELCOME_TIMEOUT_S = 10


class EventSubSession:
    def __init__(self, *, url: str, gateway: TwitchGateway, tokens: AccountTokens,
                 ingest: IngestStreamEvent, status: StatusTracker,
                 on_ready: Callable[[], None] = lambda: None) -> None:
        self._url = url
        self._gateway = gateway
        self._tokens = tokens
        self._ingest = ingest
        self._status = status
        self._on_ready = on_ready

    # --- ciclo principal -----------------------------------------------------------------
    async def run(self) -> None:
        """Corre hasta que se pierda la conexión (ConnectionLost) o falle la autorización."""
        async with AsyncExitStack() as stack:
            ws = await self._open(stack, self._url)
            session_id, keepalive = await self._welcome(ws)
            account = await self._subscribe_all(session_id)
            await self._status.update(state=st.CONNECTED, login=account.login, error="")
            self._on_ready()
            log.info("EventSub conectado como %s (%d suscripciones)", account.login, len(self._status.current.subscribed))

            while True:
                msg = await self._receive(ws, keepalive)
                kind = msg["metadata"]["message_type"]
                if kind == "notification":
                    await self._on_notification(msg)
                elif kind == "session_reconnect":
                    new_url = msg["payload"]["session"]["reconnect_url"]
                    log.info("Twitch pidió reconectar")
                    new_ws = await self._open(stack, new_url)
                    _, keepalive = await self._welcome(new_ws)   # las suscripciones se conservan
                    await ws.close()
                    ws = new_ws
                elif kind == "revocation":
                    sub = msg["payload"]["subscription"]
                    reason = f"{sub['type']}: {sub['status']}"
                    log.warning("suscripción revocada (%s)", reason)
                    await self._status.update(failed={**self._status.current.failed, sub["type"]: sub["status"]})
                    if sub["status"] in ("authorization_revoked", "user_removed"):
                        raise TwitchAuthError("Twitch revocó el permiso; vuelve a autorizar la cuenta")

    # --- piezas -------------------------------------------------------------------------
    async def _open(self, stack: AsyncExitStack, url: str):
        try:
            return await stack.enter_async_context(websockets.connect(url, open_timeout=15, max_size=2**20))
        except (OSError, WebSocketException, asyncio.TimeoutError) as exc:
            raise ConnectionLost(f"no se pudo abrir {url}: {exc}") from exc

    async def _receive(self, ws, keepalive: int) -> dict[str, Any]:
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=keepalive + KEEPALIVE_GRACE_S)
        except asyncio.TimeoutError as exc:
            raise ConnectionLost("Twitch dejó de enviar keepalives") from exc
        except WebSocketException as exc:
            raise ConnectionLost(f"conexión cerrada: {exc}") from exc
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise ConnectionLost("mensaje no válido de Twitch") from exc

    async def _welcome(self, ws) -> tuple[str, int]:
        try:
            msg = await asyncio.wait_for(self._receive(ws, WELCOME_TIMEOUT_S), timeout=WELCOME_TIMEOUT_S * 2)
        except asyncio.TimeoutError as exc:
            raise ConnectionLost("no llegó session_welcome") from exc
        if msg["metadata"]["message_type"] != "session_welcome":
            raise ConnectionLost(f"se esperaba session_welcome y llegó {msg['metadata']['message_type']}")
        session = msg["payload"]["session"]
        return session["id"], int(session.get("keepalive_timeout_seconds") or 10)

    async def _subscribe_all(self, session_id: str):
        account = await self._tokens.account()
        subscribed: list[str] = []
        failed: dict[str, str] = {}
        for spec in SPECS.values():
            missing = [s for s in spec.scopes if s not in account.scopes]
            if missing:
                failed[spec.type] = f"falta el permiso {', '.join(missing)}"
                continue
            try:
                account = await self._subscribe_one(spec, account, session_id)
                subscribed.append(spec.type)
            except TwitchApiError as exc:
                failed[spec.type] = exc.message
                log.warning("no se pudo suscribir a %s: %s", spec.type, exc.message)
        await self._status.update(subscribed=subscribed, failed=failed)
        if not subscribed:
            raise TwitchAuthError("No se pudo suscribir a ningún evento; vuelve a autorizar la cuenta")
        return account

    async def _subscribe_one(self, spec: EventSubSpec, account, session_id: str):
        try:
            await self._gateway.subscribe(account.access_token, spec.type, spec.version,
                                          spec.condition(account.user_id), session_id)
        except TwitchAuthError:       # el token pudo vencer entre medias: una renovación y un reintento
            account = await self._tokens.account(force_refresh=True)
            await self._gateway.subscribe(account.access_token, spec.type, spec.version,
                                          spec.condition(account.user_id), session_id)
        return account

    async def _on_notification(self, msg: dict[str, Any]) -> None:
        sub_type = msg["payload"]["subscription"]["type"]
        spec = SPECS.get(sub_type)
        if spec is None:
            log.debug("notificación ignorada (tipo sin spec): %s", sub_type)
            return
        mapped = spec.convert(msg["payload"]["event"])
        if mapped is None:
            return
        await self._ingest(StreamEvent(
            id=f"twitch-{msg['metadata']['message_id']}", kind=mapped.kind, user=mapped.user,
            amount=mapped.amount, message=mapped.message[:300], source="twitch", meta=mapped.meta,
        ))
