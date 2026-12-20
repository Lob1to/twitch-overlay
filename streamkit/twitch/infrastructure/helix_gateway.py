"""Cliente HTTP real de Twitch (OAuth + Helix). Es el único archivo que conoce las URLs de Twitch."""
from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

import httpx

from streamkit.twitch.domain.account import Identity, TokenSet
from streamkit.twitch.domain.errors import TwitchApiError, TwitchAuthError

log = logging.getLogger("streamkit.twitch.http")


class HelixGateway:
    def __init__(self, *, client_id: str, client_secret: str, redirect_uri: str, api_url: str, auth_url: str,
                 client: httpx.AsyncClient | None = None) -> None:
        self._id, self._secret, self._redirect = client_id, client_secret, redirect_uri
        self._api, self._auth = api_url.rstrip("/"), auth_url.rstrip("/")
        self._http = client or httpx.AsyncClient(timeout=15)

    async def aclose(self) -> None:
        await self._http.aclose()

    def authorize_url(self, state: str, scopes: tuple[str, ...]) -> str:
        query = urlencode({"client_id": self._id, "redirect_uri": self._redirect, "response_type": "code",
                           "scope": " ".join(scopes), "state": state, "force_verify": "true"})
        return f"{self._auth}/authorize?{query}"

    async def exchange_code(self, code: str) -> TokenSet:
        return await self._token({"grant_type": "authorization_code", "code": code, "redirect_uri": self._redirect})

    async def refresh(self, refresh_token: str) -> TokenSet:
        return await self._token({"grant_type": "refresh_token", "refresh_token": refresh_token})

    async def validate(self, access_token: str) -> Identity:
        res = await self._request("GET", f"{self._auth}/validate", headers={"Authorization": f"OAuth {access_token}"})
        if res.status_code == 401:
            raise TwitchAuthError("Twitch rechazó el token")
        data = self._json(res)
        return Identity(user_id=str(data["user_id"]), login=data["login"], scopes=tuple(data.get("scopes") or ()))

    async def subscribe(self, access_token: str, sub_type: str, version: str,
                        condition: dict[str, Any], session_id: str) -> None:
        res = await self._request(
            "POST", f"{self._api}/eventsub/subscriptions",
            headers={"Authorization": f"Bearer {access_token}", "Client-Id": self._id},
            json={"type": sub_type, "version": version, "condition": condition,
                  "transport": {"method": "websocket", "session_id": session_id}},
        )
        if res.status_code == 401:
            raise TwitchAuthError("El token de acceso venció")
        if res.status_code >= 400:
            raise TwitchApiError(f"{res.status_code}: {self._detail(res)}")

    # --- internos ---
    async def _token(self, data: dict[str, str]) -> TokenSet:
        res = await self._request("POST", f"{self._auth}/token",
                                  data={"client_id": self._id, "client_secret": self._secret, **data})
        if res.status_code in (400, 401):
            raise TwitchAuthError(f"Twitch rechazó la autorización: {self._detail(res)}")
        body = self._json(res)
        return TokenSet(access_token=body["access_token"], refresh_token=body.get("refresh_token", ""),
                        expires_in=int(body.get("expires_in", 3600)), scopes=tuple(body.get("scope") or ()))

    async def _request(self, method: str, url: str, **kwargs) -> httpx.Response:
        try:
            return await self._http.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise TwitchApiError(f"No se pudo hablar con Twitch: {exc}") from exc

    @staticmethod
    def _json(res: httpx.Response) -> dict[str, Any]:
        if res.status_code >= 400:
            raise TwitchApiError(f"{res.status_code}: {HelixGateway._detail(res)}")
        return res.json()

    @staticmethod
    def _detail(res: httpx.Response) -> str:
        try:
            body = res.json()
            return str(body.get("message") or body.get("error") or body)
        except ValueError:
            return res.text[:200]
