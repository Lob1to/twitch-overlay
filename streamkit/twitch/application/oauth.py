from __future__ import annotations

import secrets
import time

from streamkit.twitch.application.ports import TwitchGateway
from streamkit.twitch.domain.account import TwitchAccount
from streamkit.twitch.domain.catalog import required_scopes
from streamkit.twitch.domain.errors import TwitchAuthError
from streamkit.twitch.domain.repository import AccountRepository

STATE_TTL_S = 600


class TwitchOAuth:
    """Flujo de autorización (authorization code): login -> Twitch -> callback."""

    def __init__(self, gateway: TwitchGateway, repo: AccountRepository) -> None:
        self._gateway = gateway
        self._repo = repo
        self._states: dict[str, float] = {}

    def start(self) -> str:
        now = time.monotonic()
        self._states = {s: t for s, t in self._states.items() if t > now}   # limpia vencidos
        state = secrets.token_urlsafe(24)
        self._states[state] = now + STATE_TTL_S
        return self._gateway.authorize_url(state, required_scopes())

    async def complete(self, code: str, state: str) -> TwitchAccount:
        expires = self._states.pop(state, 0.0)
        if expires < time.monotonic():
            raise TwitchAuthError("La autorización expiró o no es válida; inténtalo de nuevo")
        tokens = await self._gateway.exchange_code(code)
        identity = await self._gateway.validate(tokens.access_token)
        account = TwitchAccount.from_tokens(identity, tokens)
        await self._repo.save(account)
        return account
