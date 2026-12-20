from __future__ import annotations

from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import NotFound
from streamkit.widgets.domain.events import WidgetDeleted
from streamkit.widgets.domain.repository import WidgetRepository


class DeleteWidget:
    def __init__(self, repo: WidgetRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(self, widget_id: str) -> None:
        if await self._repo.get(widget_id) is None:
            raise NotFound(f"No existe el widget {widget_id}")
        await self._repo.delete(widget_id)
        await self._bus.publish(WidgetDeleted(widget_id=widget_id))
