from __future__ import annotations

from streamkit.shared.application.event_bus import EventBus
from streamkit.twitch.domain import status as st
from streamkit.twitch.domain.events import TwitchStatusChanged
from streamkit.twitch.domain.status import TwitchStatus


class StatusTracker:
    """Única fuente del estado de Twitch: cada cambio se publica en el bus (y llega al panel admin)."""

    def __init__(self, bus: EventBus, configured: bool) -> None:
        self._bus = bus
        self.current = TwitchStatus(state=st.DISCONNECTED if configured else st.NOT_CONFIGURED, configured=configured)

    async def update(self, **changes) -> None:
        before = self.current.to_dict()
        for key, value in changes.items():
            setattr(self.current, key, value)
        if self.current.to_dict() != before:
            await self._bus.publish(TwitchStatusChanged(status=self.current.to_dict()))

    async def snapshot(self) -> dict:
        return self.current.to_dict()
