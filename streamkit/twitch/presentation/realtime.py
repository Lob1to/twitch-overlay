from __future__ import annotations

from streamkit.realtime.projection import project
from streamkit.twitch.application.connection import TwitchConnection
from streamkit.twitch.application.status_tracker import StatusTracker
from streamkit.twitch.domain.events import TwitchStatusChanged


def register(c, *, connection: TwitchConnection, status: StatusTracker) -> None:
    async def reconnect(_: dict) -> dict:
        await connection.restart()
        return status.current.to_dict()

    async def disconnect(_: dict) -> dict:
        await connection.disconnect()
        return status.current.to_dict()

    c.commands.register("twitch.reconnect", reconnect)
    c.commands.register("twitch.disconnect", disconnect)
    project(c.bus, c.hub, TwitchStatusChanged, "twitch.status", lambda e: e.status, channels=("admin",))
    c.snapshots.register("twitch", status.snapshot, channels=("admin",))
