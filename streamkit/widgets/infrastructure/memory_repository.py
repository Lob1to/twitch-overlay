from __future__ import annotations

from streamkit.widgets.domain.widget import Widget


class InMemoryWidgetRepository:
    """Para tests y como caché. Guarda copias para que nadie mute el estado por accidente."""

    def __init__(self) -> None:
        self._items: dict[str, Widget] = {}

    async def list(self) -> list[Widget]:
        return [w.snapshot() for w in self._items.values()]

    async def get(self, widget_id: str) -> Widget | None:
        w = self._items.get(widget_id)
        return w.snapshot() if w else None

    async def save(self, widget: Widget, *, persist: bool = True) -> None:
        self._items[widget.id] = widget.snapshot()

    async def delete(self, widget_id: str) -> None:
        self._items.pop(widget_id, None)
