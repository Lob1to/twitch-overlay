"""Bus de eventos en proceso.

- Los handlers se resuelven por jerarquía de clases (suscribirse a `DomainEvent` = recibir todo).
- Un handler que falla NO rompe a los demás: se registra con traceback y se sigue.
- `publish` espera a todos los handlers, así el flujo es determinista y fácil de depurar.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from typing import Awaitable, Callable, TypeVar

from streamkit.shared.domain.events import DomainEvent

log = logging.getLogger("streamkit.bus")

E = TypeVar("E", bound=DomainEvent)
Handler = Callable[[E], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: type[E], handler: Handler) -> None:
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: Handler) -> None:
        self.subscribe(DomainEvent, handler)

    async def publish(self, event: DomainEvent) -> None:
        for cls in type(event).__mro__:
            for handler in list(self._handlers.get(cls, ())):
                try:
                    await handler(event)
                except Exception:  # noqa: BLE001 - aislamos handlers a propósito
                    log.exception("handler %s falló con %s", getattr(handler, "__qualname__", handler), event.name)
