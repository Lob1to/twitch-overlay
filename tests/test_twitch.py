import asyncio
from datetime import timedelta

import httpx
import pytest

from streamkit.shared.application.event_bus import EventBus
from streamkit.stream_events.application.ingest_stream_event import IngestStreamEvent
from streamkit.stream_events.domain.events import StreamEventReceived
from streamkit.twitch.application.connection import TwitchConnection
from streamkit.twitch.application.eventsub_session import EventSubSession
from streamkit.twitch.application.oauth import TwitchOAuth
from streamkit.twitch.application.status_tracker import StatusTracker
from streamkit.twitch.application.tokens import AccountTokens
from streamkit.twitch.domain import status as st
from streamkit.twitch.domain.account import Identity, TokenSet, TwitchAccount, utcnow
from streamkit.twitch.domain.catalog import SPECS, load_all, required_scopes
from streamkit.twitch.domain.errors import TwitchAuthError
from streamkit.twitch.infrastructure.helix_gateway import HelixGateway
from streamkit.twitch.infrastructure.memory_repository import MemoryAccountRepository

from .fake_twitch import FakeTwitch, wait_until

load_all()
ALL_SCOPES = ("bits:read", "channel:read:subscriptions", "moderator:read:followers")


# ---------------- catálogo: traducción de notificaciones ----------------
def convert(sub_type, event):
    return SPECS[sub_type].convert(event)


def test_catalog_covers_expected_events():
    assert set(SPECS) == {"channel.cheer", "channel.subscribe", "channel.subscription.message",
                          "channel.subscription.gift", "channel.follow", "channel.raid"}
    assert set(required_scopes()) == set(ALL_SCOPES)


def test_cheer_and_anonymous():
    m = convert("channel.cheer", {"user_name": "ana", "bits": 300, "message": "hola", "is_anonymous": False})
    assert (m.kind, m.user, m.amount, m.message) == ("cheer", "ana", 300, "hola")
    assert convert("channel.cheer", {"user_name": "x", "bits": 1, "is_anonymous": True}).user == "Anónimo"


def test_subscribe_vs_gifted_sub():
    assert convert("channel.subscribe", {"user_name": "a", "is_gift": False}).kind == "subscribe"
    assert convert("channel.subscribe", {"user_name": "a", "is_gift": True}).kind == "gift_received"


def test_resub_gift_follow_raid():
    r = convert("channel.subscription.message", {"user_name": "a", "cumulative_months": 7, "message": {"text": "gg"}})
    assert (r.kind, r.amount, r.message) == ("resub", 7, "gg")
    assert convert("channel.subscription.gift", {"user_name": "g", "total": 5}).amount == 5
    assert convert("channel.follow", {"user_name": "f"}).kind == "follow"
    raid = convert("channel.raid", {"from_broadcaster_user_name": "big", "viewers": 42})
    assert (raid.kind, raid.user, raid.amount) == ("raid", "big", 42)


def test_conditions():
    assert SPECS["channel.cheer"].condition("9") == {"broadcaster_user_id": "9"}
    assert SPECS["channel.follow"].condition("9") == {"broadcaster_user_id": "9", "moderator_user_id": "9"}
    assert SPECS["channel.raid"].condition("9") == {"to_broadcaster_user_id": "9"}


# ---------------- OAuth ----------------
def make_gateway(fake: FakeTwitch) -> HelixGateway:
    return HelixGateway(client_id="cid", client_secret="secret", redirect_uri="http://localhost:8000/auth/twitch/callback",
                        api_url="http://twitch.test/helix", auth_url="http://twitch.test/oauth2",
                        client=httpx.AsyncClient(transport=fake.transport()))


async def test_oauth_flow_saves_account():
    fake, repo = FakeTwitch(), MemoryAccountRepository()
    oauth = TwitchOAuth(make_gateway(fake), repo)
    url = oauth.start()
    assert url.startswith("http://twitch.test/oauth2/authorize?") and "bits%3Aread" in url
    state = url.split("state=")[1].split("&")[0]
    account = await oauth.complete("the-code", state)
    assert (account.login, account.user_id, account.access_token) == ("streamer", "123", "access-1")
    assert (await repo.get()).refresh_token == "refresh-1"


async def test_oauth_rejects_unknown_or_reused_state():
    fake, repo = FakeTwitch(), MemoryAccountRepository()
    oauth = TwitchOAuth(make_gateway(fake), repo)
    with pytest.raises(TwitchAuthError):
        await oauth.complete("code", "nope")
    state = oauth.start().split("state=")[1].split("&")[0]
    await oauth.complete("code", state)
    with pytest.raises(TwitchAuthError):      # el state sirve una sola vez
        await oauth.complete("code", state)


async def test_tokens_refresh_when_expiring():
    fake, repo = FakeTwitch(), MemoryAccountRepository()
    old = TwitchAccount("123", "streamer", "access-1", "refresh-1", utcnow() - timedelta(seconds=1), ALL_SCOPES)
    await repo.save(old)
    tokens = AccountTokens(repo, make_gateway(fake))
    account = await tokens.account()
    assert account.access_token == "access-2" and (await repo.get()).refresh_token == "refresh-2"


# ---------------- EventSub completo contra el Twitch falso ----------------
class Rig:
    """Todo el cableado de Twitch con piezas reales y un Twitch falso por fuera."""

    def __init__(self, fake: FakeTwitch, scopes=ALL_SCOPES, expires_in=3600):
        self.fake = fake
        self.bus = EventBus()
        self.repo = MemoryAccountRepository()
        self.received: list = []
        self.bus.subscribe(StreamEventReceived, self._collect)
        self.status = StatusTracker(self.bus, configured=True)
        gateway = make_gateway(fake)
        tokens = AccountTokens(self.repo, gateway)
        ingest = IngestStreamEvent(self.bus)
        self.account = TwitchAccount("123", "streamer", "access-1", "refresh-1",
                                     utcnow() + timedelta(seconds=expires_in), tuple(scopes))
        self.connection = TwitchConnection(
            repo=self.repo, status=self.status, backoff=(0.05,),
            session_factory=lambda ready: EventSubSession(url=fake.url, gateway=gateway, tokens=tokens, ingest=ingest,
                                                          status=self.status, on_ready=ready))

    async def _collect(self, e):
        self.received.append(e.stream_event)

    async def connect(self):
        await self.repo.save(self.account)
        await self.connection.start()
        await wait_until(lambda: self.status.current.state == st.CONNECTED)


@pytest.fixture
async def fake():
    f = FakeTwitch()
    await f.start()
    yield f
    await f.stop()


async def test_connects_subscribes_and_ingests(fake):
    rig = Rig(fake)
    await rig.connect()
    try:
        assert sorted(s["type"] for s in fake.subscriptions) == sorted(SPECS)
        transport = fake.subscriptions[0]["transport"]
        assert transport["method"] == "websocket" and transport["session_id"].startswith("sess-1")
        assert rig.status.current.login == "streamer" and not rig.status.current.failed

        await fake.notify("channel.cheer", {"user_name": "ana", "bits": 250, "message": "vamos"}, "m-1")
        await wait_until(lambda: len(rig.received) == 1)
        ev = rig.received[0]
        assert (ev.kind, ev.user, ev.amount, ev.source, ev.id) == ("cheer", "ana", 250, "twitch", "twitch-m-1")

        await fake.notify("channel.cheer", {"user_name": "ana", "bits": 250}, "m-1")   # Twitch reenvía: se descarta
        await fake.notify("channel.follow", {"user_name": "nuevo"}, "m-2")
        await wait_until(lambda: len(rig.received) == 2)
        await asyncio.sleep(0.05)
        assert [e.kind for e in rig.received] == ["cheer", "follow"]
    finally:
        await rig.connection.stop()


async def test_handles_session_reconnect_without_resubscribing(fake):
    rig = Rig(fake)
    await rig.connect()
    try:
        before = len(fake.subscriptions)
        await fake.ask_reconnect()
        await wait_until(lambda: fake.connections == 2)
        await wait_until(lambda: len(fake.sockets) == 1)     # el viejo se cerró
        await fake.notify("channel.raid", {"from_broadcaster_user_name": "big", "viewers": 10}, "m-r")
        await wait_until(lambda: len(rig.received) == 1)
        assert len(fake.subscriptions) == before             # las suscripciones se conservan
    finally:
        await rig.connection.stop()


async def test_reconnects_after_connection_drop(fake):
    rig = Rig(fake)
    await rig.connect()
    try:
        await fake.drop_all()
        await wait_until(lambda: fake.connections == 2 and rig.status.current.state == st.CONNECTED)
        assert len(fake.subscriptions) == 2 * len(SPECS)     # sesión nueva => se suscribe de nuevo
    finally:
        await rig.connection.stop()


async def test_expired_token_is_refreshed_before_subscribing(fake):
    rig = Rig(fake, expires_in=10)       # vence dentro del margen de renovación
    await rig.connect()
    try:
        assert any(c["grant_type"] == "refresh_token" for c in fake.token_calls)
        assert (await rig.repo.get()).access_token == "access-2"
    finally:
        await rig.connection.stop()


async def test_401_on_subscribe_triggers_one_refresh_and_retry(fake):
    fake.reject_next_subscribe_with_401 = 1
    fake.valid_access = "access-1"
    rig = Rig(fake)
    await rig.connect()
    try:
        assert sum(c["grant_type"] == "refresh_token" for c in fake.token_calls) == 1
        assert len(fake.subscriptions) == len(SPECS) and not rig.status.current.failed
    finally:
        await rig.connection.stop()


async def test_missing_scope_skips_that_subscription(fake):
    rig = Rig(fake, scopes=("bits:read",))
    await rig.connect()
    try:
        assert set(rig.status.current.subscribed) == {"channel.cheer", "channel.raid"}
        assert "channel.follow" in rig.status.current.failed
        assert "moderator:read:followers" in rig.status.current.failed["channel.follow"]
    finally:
        await rig.connection.stop()


async def test_unrecoverable_auth_goes_to_error_state_and_stops(fake):
    fake.refresh_fails = True
    rig = Rig(fake, expires_in=1)        # ya vencido y la renovación falla
    await rig.repo.save(rig.account)
    await rig.connection.start()
    await wait_until(lambda: rig.status.current.state == st.ERROR)
    assert "autorización" in rig.status.current.error.lower()
    await asyncio.sleep(0.1)
    assert not rig.connection.running            # no reintenta en bucle una credencial muerta


async def test_revoked_authorization_goes_to_error(fake):
    rig = Rig(fake)
    await rig.connect()
    await fake.revoke("channel.cheer", "authorization_revoked")
    await wait_until(lambda: rig.status.current.state == st.ERROR)


async def test_disconnect_forgets_account(fake):
    rig = Rig(fake)
    await rig.connect()
    await rig.connection.disconnect()
    assert await rig.repo.get() is None
    assert rig.status.current.state == st.DISCONNECTED and rig.status.current.login == ""
    assert not rig.connection.running


async def test_start_without_account_or_config():
    bus = EventBus()
    status = StatusTracker(bus, configured=False)
    conn = TwitchConnection(repo=MemoryAccountRepository(), status=status, session_factory=lambda r: None)
    await conn.start()
    assert status.current.state == st.NOT_CONFIGURED
    status2 = StatusTracker(bus, configured=True)
    conn2 = TwitchConnection(repo=MemoryAccountRepository(), status=status2, session_factory=lambda r: None)
    await conn2.start()
    assert status2.current.state == st.DISCONNECTED and not conn2.running
