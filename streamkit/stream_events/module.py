"""Módulo stream_events: ingesta única de eventos + simulador + catálogo de tipos."""
from __future__ import annotations

from streamkit.realtime.projection import project
from streamkit.stream_events.application.ingest_stream_event import IngestStreamEvent
from streamkit.stream_events.application.simulate_stream_event import SimulateStreamEvent
from streamkit.stream_events.domain.events import StreamEventReceived
from streamkit.stream_events.domain.kinds import kinds_as_dicts


def setup(c) -> None:
    ingest = IngestStreamEvent(c.bus)
    simulate = SimulateStreamEvent(ingest)
    c.provide("stream_events.ingest", ingest)

    async def event_simulate(p: dict) -> dict:
        event = await simulate(p.get("kind", ""), p.get("user", "TestUser"), p.get("amount"), p.get("message", ""))
        return event.to_dict()

    c.commands.register("event.simulate", event_simulate)

    async def kinds() -> list[dict]:
        return kinds_as_dicts()

    c.snapshots.register("event_kinds", kinds)
    project(c.bus, c.hub, StreamEventReceived, "stream.event", lambda e: e.stream_event.to_dict(), channels=("admin",))
