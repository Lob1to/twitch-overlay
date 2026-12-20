from dataclasses import dataclass, field
from typing import Any

from streamkit.shared.domain.events import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AlertTriggered(DomainEvent):
    """Un widget de alerta debe mostrarse ahora con este contenido ya renderizado."""

    widget_id: str
    alert_id: str
    kind: str
    user: str
    amount: int
    title: str
    text: str
    meta: dict[str, Any] = field(default_factory=dict)
