"""El estado inicial que recibe un cliente al conectarse se arma con piezas que aporta cada módulo."""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from streamkit.realtime.protocol import ALL_CHANNELS

Provider = Callable[[], Awaitable[Any]]


class SnapshotRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, tuple[Provider, frozenset[str]]] = {}

    def register(self, key: str, provider: Provider, *, channels: tuple[str, ...] = ALL_CHANNELS) -> None:
        if key in self._providers:
            raise ValueError(f"Snapshot duplicado: {key}")
        self._providers[key] = (provider, frozenset(channels))

    async def build(self, channel: str) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, (provider, channels) in self._providers.items():
            if channel in channels:
                out[key] = await provider()
        return out
