from dataclasses import dataclass, field
from typing import Any

from streamkit.shared.domain.events import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AlertTriggered(DomainEvent):
    """Un widget de alerta debe mostrarse ahora. `title`/`text` son para la tarjeta clásica; `variables` para los diseños."""

    widget_id: str
    alert_id: str
    kind: str
    user: str
    amount: int
    title: str
    text: str
    variables: dict[str, Any] = field(default_factory=dict)   # valores para las plantillas {user} {amount}... de los diseños
    meta: dict[str, Any] = field(default_factory=dict)
