from __future__ import annotations

from streamkit.alerts.application.route_stream_event import build_alert
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.ids import new_id
from streamkit.stream_events.domain.kinds import KINDS
from streamkit.stream_events.domain.stream_event import StreamEvent
from streamkit.widgets.application.queries import WidgetQueries


class PlayTestAlert:
    """Dispara una alerta de prueba SOLO en ese widget; no toca metas ni el resto de alertas."""

    def __init__(self, widgets: WidgetQueries, bus: EventBus) -> None:
        self._widgets = widgets
        self._bus = bus

    async def __call__(self, widget_id: str, kind: str | None = None) -> None:
        widget = await self._widgets.get(widget_id)
        if widget.type != "alert":
            raise ValidationError("Ese widget no es una alerta")
        triggers = widget.config.get("triggers") or ["subscribe"]
        chosen = kind if kind in KINDS else triggers[0]
        spec = KINDS[chosen]
        event = StreamEvent(
            id=f"test-{new_id()}", kind=chosen, user="UsuarioPrueba",
            amount=max(spec.default_amount, int(widget.config.get("min_amount", 0))),
            message=spec.default_message or "Mensaje de prueba", source="test",
        )
        await self._bus.publish(build_alert(widget, event))
