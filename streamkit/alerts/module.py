from __future__ import annotations

from streamkit.alerts.application.detach_deleted_design import DetachDeletedDesign
from streamkit.alerts.application.play_test_alert import PlayTestAlert
from streamkit.alerts.application.route_stream_event import RouteStreamEventToAlerts
from streamkit.alerts.presentation import realtime
from streamkit.designs.domain.events import DesignDeleted
from streamkit.stream_events.domain.events import StreamEventReceived


def setup(c) -> None:
    widgets = c.require("widgets.queries")
    c.bus.subscribe(StreamEventReceived, RouteStreamEventToAlerts(widgets, c.bus))
    c.bus.subscribe(DesignDeleted, DetachDeletedDesign(widgets, c.require("widgets.update")))
    realtime.register(c, test_alert=PlayTestAlert(widgets, c.bus))
