"""Helper para proyectar eventos de dominio a mensajes WebSocket con una sola línea."""
from __future__ import annotations

from typing import Any, Callable, Iterable

from streamkit.realtime.hub import ConnectionHub
from streamkit.realtime.protocol import ALL_CHANNELS, message
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.events import DomainEvent


def project(
    bus: EventBus,
    hub: ConnectionHub,
    event_type: type[DomainEvent],
    msg_type: str,
    serialize: Callable[[Any], Any],
    *,
    channels: Iterable[str] = ALL_CHANNELS,
) -> None:
    """Cuando ocurre `event_type`, envía `{type: msg_type, payload: serialize(event)}` a los canales."""
    channels = tuple(channels)

    async def _handler(event: DomainEvent) -> None:
        await hub.broadcast(message(msg_type, serialize(event)), channels)

    bus.subscribe(event_type, _handler)
