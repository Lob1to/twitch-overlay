from __future__ import annotations

from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.ids import new_id
from streamkit.stream_events.application.ingest_stream_event import IngestStreamEvent
from streamkit.stream_events.domain.kinds import KINDS
from streamkit.stream_events.domain.stream_event import StreamEvent


class SimulateStreamEvent:
    """Inyecta un evento falso por el mismo camino que uno real (para probar sin Twitch)."""

    def __init__(self, ingest: IngestStreamEvent) -> None:
        self._ingest = ingest

    async def __call__(self, kind: str, user: str = "TestUser", amount: int | None = None, message: str = "") -> StreamEvent:
        spec = KINDS.get(kind)
        if spec is None:
            raise ValidationError(f"Tipo de evento desconocido: {kind}")
        try:
            amount_value = int(amount) if amount is not None else spec.default_amount
        except (TypeError, ValueError):
            raise ValidationError("amount debe ser un entero") from None
        if amount_value < 0:
            raise ValidationError("amount no puede ser negativo")
        event = StreamEvent(
            id=f"sim-{new_id()}",
            kind=kind,
            user=(user or "TestUser")[:40],
            amount=amount_value,
            message=(message or spec.default_message)[:300],
            source="simulator",
        )
        await self._ingest(event)
        return event
