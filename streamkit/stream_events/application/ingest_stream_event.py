from __future__ import annotations

import logging
from collections import OrderedDict

from streamkit.shared.application.event_bus import EventBus
from streamkit.stream_events.domain.events import StreamEventReceived
from streamkit.stream_events.domain.stream_event import StreamEvent

log = logging.getLogger("streamkit.stream_events")


class IngestStreamEvent:
    """Único camino de entrada de eventos. Descarta duplicados (Twitch puede reenviar)."""

    def __init__(self, bus: EventBus, memory: int = 500) -> None:
        self._bus = bus
        self._seen: OrderedDict[str, None] = OrderedDict()
        self._memory = memory

    async def __call__(self, event: StreamEvent) -> bool:
        if event.id in self._seen:
            log.debug("evento duplicado ignorado: %s", event.id)
            return False
        self._seen[event.id] = None
        while len(self._seen) > self._memory:
            self._seen.popitem(last=False)
        log.info("evento %s de %s (amount=%s) vía %s", event.kind, event.user, event.amount, event.source)
        await self._bus.publish(StreamEventReceived(stream_event=event))
        return True
