"""Reglas del dominio y piezas aisladas (sin servidor)."""
import asyncio

import pytest

from streamkit.alerts.domain.templating import render_template
from streamkit.goals.domain.goal import Goal
from streamkit.goals.domain.metrics import get_metric, load_all as load_metrics
from streamkit.realtime.hub import ConnectionHub
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.events import DomainEvent
from streamkit.stream_events.application.ingest_stream_event import IngestStreamEvent
from streamkit.stream_events.application.simulate_stream_event import SimulateStreamEvent
from streamkit.stream_events.domain.stream_event import StreamEvent
from streamkit.widgets.domain.widget import Widget
from streamkit.widgets.domain.widget_type import widget_types
from streamkit.widgets.infrastructure.cached_repository import CachedWidgetRepository
from streamkit.widgets.infrastructure.memory_repository import InMemoryWidgetRepository
from streamkit.widgets.types import load_all as load_types

load_metrics()
load_types()


# ---------------------------------------------------------------- metas
def test_goal_rules():
    goal = Goal.create("  Mi meta ", "bits", target=0, current=-5)
    assert (goal.name, goal.target, goal.current) == ("Mi meta", 1, 0)
    goal.set_target(200)
    goal.add(50)
    assert (goal.current, goal.percent) == (50, 25.0)
    goal.add(-999)
    assert goal.current == 0
    with pytest.raises(ValidationError):
        goal.rename("   ")
    with pytest.raises(ValidationError):
        goal.add("abc")


@pytest.mark.parametrize("metric, kind, amount, expected", [
    ("bits", "cheer", 250, 250), ("bits", "follow", 0, 0), ("bits", "subscribe", 0, 0),
    ("subs", "subscribe", 0, 1), ("subs", "resub", 12, 1), ("subs", "gift", 5, 5), ("subs", "gift_received", 0, 0),
    ("follows", "follow", 0, 1), ("follows", "cheer", 500, 0),
])
def test_metrics_extract(metric, kind, amount, expected):
    event = StreamEvent(id="e", kind=kind, amount=amount)
    assert get_metric(metric).extract(event) == expected


def test_unknown_metric():
    with pytest.raises(ValidationError):
        get_metric("inventada")


# ---------------------------------------------------------------- plantillas de alertas
def test_templates():
    values = {"user": "Ana", "amount": 100, "message": "hola", "kind": "cheer"}
    assert render_template("{user} dio {amount} bits: {message}", values) == "Ana dio 100 bits: hola"
    assert render_template("{desconocida} y {user}", values) == "{desconocida} y Ana"
    assert render_template("{user.__class__}", values) == "{user.__class__}"      # sin acceso a atributos
    assert render_template("", values) == "" and render_template(None, values) == ""


# ---------------------------------------------------------------- tipos de widget
def test_widget_type_normalize_fills_defaults_and_drops_unknown_keys():
    cfg = widget_types.get("goal_bar").normalize({"title": "X", "clave_rara": 1})
    assert cfg["title"] == "X" and "clave_rara" not in cfg
    assert cfg["icon"] == "/static/icons/microphone.svg" and cfg["complete_text"] == ""


@pytest.mark.parametrize("type_, config", [
    ("goal_bar", {"label_bg": "no-color"}),
    ("goal_bar", {"align": "centro"}),
    ("custom", {"image": "javascript:alert(1)"}),
    ("custom", {"image": "data:text/html,<script>"}),
    ("custom", {"font_size": "grande"}),
    ("alert", {"triggers": "cheer"}),
])
def test_widget_type_rejects_invalid(type_, config):
    with pytest.raises(ValidationError):
        widget_types.get(type_).normalize(config)


def test_widget_type_clamps_numbers_and_filters_lists():
    cfg = widget_types.get("alert").normalize({"duration_ms": 10, "volume": 5, "triggers": ["cheer", "inventado"]})
    assert cfg["duration_ms"] == 1000 and cfg["volume"] == 1 and cfg["triggers"] == ["cheer"]


def test_every_type_has_valid_defaults_and_presets():
    for wtype in widget_types.all():
        wtype.normalize(wtype.defaults())
        for preset in wtype.presets:
            wtype.normalize({**wtype.defaults(), **preset.config})


def test_widget_geometry_is_clamped():
    w = Widget.create("custom", "  ", 99999, -99999, {})
    assert w.name == "custom"
    assert (w.x, w.y) == (3840.0, -1080.0)
    w.set_scale(0)
    assert w.scale == 0.1
    with pytest.raises(ValidationError):
        w.move_to("a", 1)


async def test_cached_repository_does_not_persist_while_dragging():
    inner = InMemoryWidgetRepository()
    saves = []
    original = inner.save

    async def counting_save(widget, *, persist=True):
        saves.append(widget.x)
        await original(widget, persist=persist)

    inner.save = counting_save
    repo = CachedWidgetRepository(inner)
    w = Widget.create("custom", "w", 0, 0, {})
    await repo.save(w)
    for x in range(1, 30):                       # 29 movimientos mientras se arrastra
        w.x = x
        await repo.save(w, persist=False)
    assert saves == [0] and (await repo.get(w.id)).x == 29
    w.x = 30
    await repo.save(w, persist=True)             # al soltar sí se guarda
    assert saves == [0, 30]


# ---------------------------------------------------------------- bus de eventos y simulador
class Ping(DomainEvent):
    pass


async def test_event_bus_isolates_failing_handlers_and_matches_base_classes():
    bus, got = EventBus(), []

    async def broken(_):
        raise RuntimeError("falla a propósito")

    async def ok(event):
        got.append(event.name)

    bus.subscribe(Ping, broken)
    bus.subscribe(Ping, ok)
    bus.subscribe_all(ok)                          # DomainEvent: recibe todo
    await bus.publish(Ping())
    assert got == ["Ping", "Ping"]


async def test_ingest_dedupes_and_forgets_old_ids():
    bus = EventBus()
    seen = []

    async def collect(e):
        seen.append(e.stream_event.id)

    from streamkit.stream_events.domain.events import StreamEventReceived
    bus.subscribe(StreamEventReceived, collect)
    ingest = IngestStreamEvent(bus, memory=3)
    assert await ingest(StreamEvent(id="a", kind="follow")) is True
    assert await ingest(StreamEvent(id="a", kind="follow")) is False
    for i in "bcd":
        await ingest(StreamEvent(id=i, kind="follow"))
    assert await ingest(StreamEvent(id="a", kind="follow")) is True        # ya se olvidó (memoria acotada)
    assert seen == ["a", "b", "c", "d", "a"]


async def test_simulator_defaults_and_limits():
    bus = EventBus()
    sim = SimulateStreamEvent(IngestStreamEvent(bus))
    ev = await sim("cheer")
    assert (ev.amount, ev.user, ev.source) == (100, "TestUser", "simulator")
    assert (await sim("subscribe", user="x" * 100)).user == "x" * 40
    with pytest.raises(ValidationError):
        await sim("raid", amount=-1)


# ---------------------------------------------------------------- hub: un cliente colgado no bloquea
class FrozenSocket:
    async def send_text(self, _):
        await asyncio.sleep(60)


class OkSocket:
    def __init__(self):
        self.sent = []

    async def send_text(self, data):
        self.sent.append(data)


async def test_hub_drops_unresponsive_client_without_blocking_others(monkeypatch):
    import streamkit.realtime.hub as hub_module

    monkeypatch.setattr(hub_module, "SEND_TIMEOUT_S", 0.05)
    hub, good, frozen = ConnectionHub(), OkSocket(), FrozenSocket()
    hub.add(good, "overlay")
    hub.add(frozen, "overlay")
    started = asyncio.get_running_loop().time()
    await hub.broadcast({"type": "x", "payload": 1})
    assert asyncio.get_running_loop().time() - started < 1
    assert len(good.sent) == 1 and hub.counts()["overlay"] == 1
