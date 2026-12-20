"""Catálogo de tipos de evento. Agregar un tipo nuevo = una línea `register_kind`."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EventKind:
    key: str
    label: str
    amount_label: str = ""       # "" => el evento no usa `amount`
    default_amount: int = 0
    default_message: str = ""


KINDS: dict[str, EventKind] = {}


def register_kind(kind: EventKind) -> EventKind:
    KINDS[kind.key] = kind
    return kind


register_kind(EventKind("cheer", "Bits", "bits", 100, "¡Vamos!"))
register_kind(EventKind("subscribe", "Suscripción"))
register_kind(EventKind("resub", "Resuscripción", "meses", 3, "Aquí sigo"))
register_kind(EventKind("gift", "Subs regaladas", "subs", 5))
register_kind(EventKind("gift_received", "Sub recibida de regalo"))
register_kind(EventKind("follow", "Follow"))
register_kind(EventKind("raid", "Raid", "viewers", 25))


def kinds_as_dicts() -> list[dict]:
    return [
        {
            "key": k.key,
            "label": k.label,
            "amount_label": k.amount_label,
            "default_amount": k.default_amount,
            "default_message": k.default_message,
        }
        for k in KINDS.values()
    ]
