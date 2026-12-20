from __future__ import annotations

from typing import Any

from streamkit.designs.domain.design import Design
from streamkit.designs.domain.events import DesignChanged
from streamkit.designs.domain.repository import DesignRepository
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import NotFound


class UpdateDesign:
    """Cambia nombre, ajustes y/o capas. `layers`, si viene, reemplaza la lista completa (el editor manda el documento)."""

    def __init__(self, repo: DesignRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(self, design_id: str, patch: dict[str, Any]) -> Design:
        design = await self._repo.get(design_id)
        if design is None:
            raise NotFound(f"No existe el diseño {design_id}")
        draft = design.snapshot()      # si algo falla a la mitad no queda un diseño a medias
        draft.apply(patch)
        await self._repo.save(draft)
        await self._bus.publish(DesignChanged(design=draft.snapshot()))
        return draft
