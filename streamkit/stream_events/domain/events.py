from dataclasses import dataclass

from streamkit.shared.domain.events import DomainEvent
from streamkit.stream_events.domain.stream_event import StreamEvent


@dataclass(frozen=True, kw_only=True)
class StreamEventReceived(DomainEvent):
    """Llegó un evento del stream (ya normalizado). Es el punto de entrada de toda reacción."""

    stream_event: StreamEvent
