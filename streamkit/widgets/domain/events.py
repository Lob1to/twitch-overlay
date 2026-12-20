from dataclasses import dataclass

from streamkit.shared.domain.events import DomainEvent
from streamkit.widgets.domain.widget import Widget


@dataclass(frozen=True, kw_only=True)
class WidgetCreated(DomainEvent):
    widget: Widget


@dataclass(frozen=True, kw_only=True)
class WidgetChanged(DomainEvent):
    widget: Widget


@dataclass(frozen=True, kw_only=True)
class WidgetDeleted(DomainEvent):
    widget_id: str
