from __future__ import annotations

import asyncio
import logging
from typing import Callable

from streamkit.twitch.application.eventsub_session import EventSubSession
from streamkit.twitch.application.status_tracker import StatusTracker
from streamkit.twitch.domain import status as st
from streamkit.twitch.domain.errors import TwitchAuthError
from streamkit.twitch.domain.repository import AccountRepository

log = logging.getLogger("streamkit.twitch.connection")

SessionFactory = Callable[[Callable[[], None]], EventSubSession]


class TwitchConnection:
    """Supervisa la sesión de EventSub: la arranca, la reintenta con espera creciente y la detiene."""

    def __init__(self, *, repo: AccountRepository, status: StatusTracker, session_factory: SessionFactory,
                 backoff: tuple[float, ...] = (1, 2, 5, 10, 30)) -> None:
        self._repo = repo
        self._status = status
        self._factory = session_factory
        self._backoff = backoff
        self._task: asyncio.Task | None = None
        self._attempt = 0

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    async def start(self) -> None:
        """Conecta si hay credenciales de la app y una cuenta autorizada; si no, deja el estado claro."""
        if self.running:
            return
        if not self._status.current.configured:
            await self._status.update(state=st.NOT_CONFIGURED)
            return
        account = await self._repo.get()
        if account is None:
            await self._status.update(state=st.DISCONNECTED, login="", subscribed=[], failed={})
            return
        await self._status.update(state=st.CONNECTING, login=account.login, error="")
        self._task = asyncio.create_task(self._supervise(), name="twitch-eventsub")

    async def stop(self) -> None:
        task, self._task = self._task, None
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def restart(self) -> None:
        await self.stop()
        await self.start()

    async def disconnect(self) -> None:
        """Corta la conexión y olvida la cuenta (los tokens se borran)."""
        await self.stop()
        await self._repo.delete()
        await self._status.update(state=st.DISCONNECTED, login="", subscribed=[], failed={}, error="")

    def _ready(self) -> None:
        self._attempt = 0

    async def _supervise(self) -> None:
        while True:
            try:
                await self._factory(self._ready).run()
            except asyncio.CancelledError:
                raise
            except TwitchAuthError as exc:
                log.error("autorización de Twitch inválida: %s", exc.message)
                await self._status.update(state=st.ERROR, error=exc.message, subscribed=[])
                return
            except Exception as exc:  # noqa: BLE001 - cualquier fallo de red: reintentar
                log.warning("EventSub se desconectó: %s", exc)
                reason = str(exc)
            else:
                reason = "la conexión terminó"
            delay = self._backoff[min(self._attempt, len(self._backoff) - 1)]
            self._attempt += 1
            await self._status.update(state=st.RECONNECTING, error=reason, subscribed=[])
            log.info("reintentando en %ss (intento %d)", delay, self._attempt)
            await asyncio.sleep(delay)
