from __future__ import annotations

import logging

from streamkit.alerts.domain.events import AlertTriggered
from streamkit.alerts.domain.templating import render_template
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.ids import new_id
from streamkit.stream_events.domain.events import StreamEventReceived
from streamkit.stream_events.domain.kinds import KINDS
from streamkit.stream_events.domain.stream_event import StreamEvent
from streamkit.widgets.application.queries import WidgetQueries
from streamkit.widgets.domain.widget import Widget

log = logging.getLogger("streamkit.alerts")


def alert_variables(event: StreamEvent) -> dict[str, object]:
    """Valores disponibles en las plantillas (ver `alerts/domain/variables.py`)."""
    kind = KINDS.get(event.kind)
    return {
        "user": event.user, "amount": event.amount, "message": event.message, "kind": event.kind,
        "kind_label": kind.label if kind else event.kind, "amount_label": kind.amount_label if kind else "",
    }


def build_alert(widget: Widget, event: StreamEvent) -> AlertTriggered:
    values = alert_variables(event)
    cfg = widget.config
    return AlertTriggered(
        widget_id=widget.id,
        alert_id=new_id(),
        kind=event.kind,
        user=event.user,
        amount=event.amount,
        title=render_template(cfg.get("title_template", ""), values),
        text=render_template(cfg.get("message_template", ""), values),
        variables=values,
    )


class RouteStreamEventToAlerts:
    """Cada widget de tipo `alert` visible decide por sí mismo si el evento le corresponde."""

    def __init__(self, widgets: WidgetQueries, bus: EventBus) -> None:
        self._widgets = widgets
        self._bus = bus

    async def __call__(self, received: StreamEventReceived) -> None:
        event = received.stream_event
        for widget in await self._widgets.list():
            if widget.type != "alert" or not widget.visible:
                continue
            cfg = widget.config
            if event.kind not in cfg.get("triggers", []):
                continue
            if event.amount < cfg.get("min_amount", 0):
                continue
            log.info("alerta '%s' <- %s de %s", widget.name, event.kind, event.user)
            await self._bus.publish(build_alert(widget, event))
