"""Registro de comandos que el panel admin puede enviar por WebSocket.

Cada módulo registra los suyos; el realtime no conoce a ningún módulo.
"""
from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable

from streamkit.realtime.protocol import ADMIN
from streamkit.shared.domain.errors import Forbidden, UnknownCommand

log = logging.getLogger("streamkit.commands")

CommandHandler = Callable[[dict[str, Any]], Awaitable[Any]]


class CommandRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, tuple[CommandHandler, frozenset[str]]] = {}

    def register(self, name: str, handler: CommandHandler, *, channels: tuple[str, ...] = (ADMIN,)) -> None:
        if name in self._handlers:
            raise ValueError(f"Comando duplicado: {name}")
        self._handlers[name] = (handler, frozenset(channels))

    def names(self) -> list[str]:
        return sorted(self._handlers)

    async def dispatch(self, channel: str, name: str, payload: dict[str, Any]) -> Any:
        entry = self._handlers.get(name)
        if entry is None:
            raise UnknownCommand(f"Comando desconocido: {name}")
        handler, channels = entry
        if channel not in channels:
            raise Forbidden(f"El canal '{channel}' no puede ejecutar {name}")
        log.debug("comando %s %s", name, payload)
        return await handler(payload or {})
