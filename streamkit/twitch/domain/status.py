"""Estado de la conexión con Twitch, tal como lo ve el panel admin."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

NOT_CONFIGURED = "not_configured"   # faltan TWITCH_CLIENT_ID / TWITCH_CLIENT_SECRET
DISCONNECTED = "disconnected"       # configurado, pero sin cuenta autorizada
CONNECTING = "connecting"
CONNECTED = "connected"
RECONNECTING = "reconnecting"
ERROR = "error"                     # requiere acción del usuario (volver a autorizar)


@dataclass
class TwitchStatus:
    state: str = DISCONNECTED
    configured: bool = False
    login: str = ""
    subscribed: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "state": self.state, "configured": self.configured, "login": self.login,
            "subscribed": list(self.subscribed), "failed": dict(self.failed), "error": self.error,
        }
