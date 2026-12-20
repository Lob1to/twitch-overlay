from __future__ import annotations

from typing import Protocol

from streamkit.twitch.domain.account import TwitchAccount


class AccountRepository(Protocol):
    """Solo hay una cuenta conectada a la vez (el canal del streamer)."""

    async def get(self) -> TwitchAccount | None: ...
    async def save(self, account: TwitchAccount) -> None: ...
    async def delete(self) -> None: ...
