"""Módulo twitch: OAuth + EventSub. Convierte lo que pasa en el canal en `StreamEvent`s."""
from __future__ import annotations

from streamkit.twitch.application.connection import TwitchConnection
from streamkit.twitch.application.eventsub_session import EventSubSession
from streamkit.twitch.application.oauth import TwitchOAuth
from streamkit.twitch.application.status_tracker import StatusTracker
from streamkit.twitch.application.tokens import AccountTokens
from streamkit.twitch.domain.catalog import load_all
from streamkit.twitch.infrastructure.django_repository import DjangoAccountRepository
from streamkit.twitch.infrastructure.helix_gateway import HelixGateway
from streamkit.twitch.presentation import realtime
from streamkit.twitch.presentation.router import build_router


def setup(c) -> None:
    load_all()   # registra todas las suscripciones EventSub del paquete `catalog`
    s = c.settings
    repo = DjangoAccountRepository()
    gateway = HelixGateway(client_id=s.twitch_client_id, client_secret=s.twitch_client_secret,
                           redirect_uri=s.twitch_redirect_uri, api_url=s.twitch_api_url, auth_url=s.twitch_auth_url)
    status = StatusTracker(c.bus, configured=s.twitch_configured)
    tokens = AccountTokens(repo, gateway)
    ingest = c.require("stream_events.ingest")

    def session_factory(on_ready):
        return EventSubSession(url=s.twitch_eventsub_url, gateway=gateway, tokens=tokens,
                               ingest=ingest, status=status, on_ready=on_ready)

    connection = TwitchConnection(repo=repo, status=status, session_factory=session_factory)
    c.provide("twitch.connection", connection)
    c.provide("twitch.gateway", gateway)
    c.routers.append(build_router(TwitchOAuth(gateway, repo), connection, status, s.admin_token, s.allowed_hosts))
    realtime.register(c, connection=connection, status=status)


async def startup(c) -> None:
    await c.require("twitch.connection").start()


async def shutdown(c) -> None:
    await c.require("twitch.connection").stop()
    await c.require("twitch.gateway").aclose()
