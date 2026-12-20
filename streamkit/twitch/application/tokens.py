from __future__ import annotations

import asyncio
import logging

from streamkit.twitch.application.ports import TwitchGateway
from streamkit.twitch.domain.account import TwitchAccount
from streamkit.twitch.domain.errors import TwitchAuthError
from streamkit.twitch.domain.repository import AccountRepository

log = logging.getLogger("streamkit.twitch.tokens")


class AccountTokens:
    """Entrega un token de acceso vigente, renovándolo cuando está por vencer (o a la fuerza)."""

    def __init__(self, repo: AccountRepository, gateway: TwitchGateway) -> None:
        self._repo = repo
        self._gateway = gateway
        self._lock = asyncio.Lock()

    async def account(self, *, force_refresh: bool = False) -> TwitchAccount:
        async with self._lock:
            account = await self._repo.get()
            if account is None:
                raise TwitchAuthError("No hay ninguna cuenta de Twitch conectada")
            if force_refresh or account.expires_soon():
                log.info("renovando token de %s", account.login)
                tokens = await self._gateway.refresh(account.refresh_token)   # TwitchAuthError si ya no vale
                account = account.with_tokens(tokens)
                await self._repo.save(account)
            return account
