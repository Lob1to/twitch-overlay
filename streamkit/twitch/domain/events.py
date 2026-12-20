from dataclasses import dataclass
from typing import Any

from streamkit.shared.domain.events import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TwitchStatusChanged(DomainEvent):
    status: dict[str, Any]
