"""La cuenta de Twitch (el canal del streamer) y sus credenciales."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class TokenSet:
    access_token: str
    refresh_token: str
    expires_in: int
    scopes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Identity:
    user_id: str
    login: str
    scopes: tuple[str, ...] = ()


@dataclass(frozen=True)
class TwitchAccount:
    user_id: str
    login: str
    access_token: str
    refresh_token: str
    expires_at: datetime
    scopes: tuple[str, ...] = ()

    @classmethod
    def from_tokens(cls, identity: Identity, tokens: TokenSet, now: datetime | None = None) -> "TwitchAccount":
        now = now or utcnow()
        return cls(
            user_id=identity.user_id, login=identity.login,
            access_token=tokens.access_token, refresh_token=tokens.refresh_token,
            expires_at=now + timedelta(seconds=tokens.expires_in),
            scopes=tokens.scopes or identity.scopes,
        )

    def with_tokens(self, tokens: TokenSet, now: datetime | None = None) -> "TwitchAccount":
        now = now or utcnow()
        return replace(
            self, access_token=tokens.access_token,
            refresh_token=tokens.refresh_token or self.refresh_token,
            expires_at=now + timedelta(seconds=tokens.expires_in),
            scopes=tokens.scopes or self.scopes,
        )

    def expires_soon(self, margin_s: int = 120, now: datetime | None = None) -> bool:
        return (now or utcnow()) + timedelta(seconds=margin_s) >= self.expires_at
