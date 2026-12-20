from __future__ import annotations

from streamkit.twitch.domain.account import TwitchAccount


class MemoryAccountRepository:
    """Para pruebas: misma interfaz que el repositorio de Django, sin base de datos."""

    def __init__(self) -> None:
        self._account: TwitchAccount | None = None

    async def get(self) -> TwitchAccount | None:
        return self._account

    async def save(self, account: TwitchAccount) -> None:
        self._account = account

    async def delete(self) -> None:
        self._account = None
