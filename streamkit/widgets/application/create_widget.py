from __future__ import annotations

from typing import Any

from streamkit.shared.application.event_bus import EventBus
from streamkit.widgets.domain.events import WidgetCreated
from streamkit.widgets.domain.repository import WidgetRepository
from streamkit.widgets.domain.widget import Widget
from streamkit.widgets.domain.widget_type import widget_types


class CreateWidget:
    def __init__(self, repo: WidgetRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(
        self,
        type_: str,
        *,
        name: str = "",
        x: float | None = None,
        y: float | None = None,
        config: dict[str, Any] | None = None,
    ) -> Widget:
        wtype = widget_types.get(type_)
        normalized = wtype.normalize({**wtype.defaults(), **(config or {})})
        px, py = wtype.default_position
        widget = Widget.create(
            type_=wtype.key,
            name=name or wtype.label,
            x=px if x is None else x,
            y=py if y is None else y,
            config=normalized,
        )
        await self._repo.save(widget)
        await self._bus.publish(WidgetCreated(widget=widget.snapshot()))
        return widget
