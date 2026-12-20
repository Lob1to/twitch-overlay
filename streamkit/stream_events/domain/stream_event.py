"""Lenguaje común de todo lo que pasa en el stream, venga de Twitch o del simulador."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class StreamEvent:
    id: str
    kind: str                      # ver kinds.py
    user: str = ""
    amount: int = 0                # bits, subs regaladas, meses, viewers...
    message: str = ""
    source: str = "twitch"         # twitch | simulator | ...
    meta: dict[str, Any] = field(default_factory=dict)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "user": self.user,
            "amount": self.amount,
            "message": self.message,
            "source": self.source,
            "meta": self.meta,
            "occurred_at": self.occurred_at.isoformat(),
        }
