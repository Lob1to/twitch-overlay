from __future__ import annotations

from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import NotFound
from streamkit.widgets.domain.events import WidgetChanged
from streamkit.widgets.domain.repository import WidgetRepository
from streamkit.widgets.domain.widget import Widget


class MoveWidget:
    """Mover mientras se arrastra (`commit=False`) no escribe en base de datos; al soltar sí."""

    def __init__(self, repo: WidgetRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(self, widget_id: str, x: float, y: float, *, commit: bool = True) -> Widget:
        widget = await self._repo.get(widget_id)
        if widget is None:
            raise NotFound(f"No existe el widget {widget_id}")
        draft = widget.snapshot()
        draft.move_to(x, y)
        await self._repo.save(draft, persist=commit)
        await self._bus.publish(WidgetChanged(widget=draft.snapshot()))
        return draft
