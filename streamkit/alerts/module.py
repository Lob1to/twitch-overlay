from __future__ import annotations

from streamkit.alerts.application.route_stream_event import RouteStreamEventToAlerts
from streamkit.alerts.application.play_test_alert import PlayTestAlert
from streamkit.alerts.presentation import realtime
from streamkit.stream_events.domain.events import StreamEventReceived


def setup(c) -> None:
    widgets = c.require("widgets.queries")
    c.bus.subscribe(StreamEventReceived, RouteStreamEventToAlerts(widgets, c.bus))
    realtime.register(c, test_alert=PlayTestAlert(widgets, c.bus))
