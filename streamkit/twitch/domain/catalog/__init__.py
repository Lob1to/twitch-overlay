"""Catálogo de suscripciones EventSub: qué le pedimos a Twitch y cómo se traduce a un StreamEvent.

Cada archivo de este paquete registra UNA suscripción con `register(EventSubSpec(...))` y se importa
solo. Para escuchar algo nuevo de Twitch: agrega un archivo aquí (y, si es un tipo de evento nuevo,
una línea `register_kind` en stream_events/domain/kinds.py). No hay que tocar nada más.
"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class Mapped:
    """Resultado de traducir una notificación de Twitch al lenguaje común del stream."""

    kind: str
    user: str = ""
    amount: int = 0
    message: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EventSubSpec:
    type: str                                          # p. ej. "channel.cheer"
    version: str
    scopes: tuple[str, ...]                            # permisos OAuth que necesita ("" = ninguno)
    condition: Callable[[str], dict[str, str]]         # id del canal -> condición de la suscripción
    convert: Callable[[dict[str, Any]], Mapped | None]  # `event` de Twitch -> Mapped (None = ignorar)


SPECS: dict[str, EventSubSpec] = {}


def register(spec: EventSubSpec) -> EventSubSpec:
    SPECS[spec.type] = spec
    return spec


def broadcaster(user_id: str) -> dict[str, str]:
    return {"broadcaster_user_id": user_id}


def load_all() -> None:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")


def required_scopes() -> tuple[str, ...]:
    return tuple(sorted({s for spec in SPECS.values() for s in spec.scopes}))
