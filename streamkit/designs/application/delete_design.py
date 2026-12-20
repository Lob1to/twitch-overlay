from __future__ import annotations

from streamkit.designs.domain.events import DesignDeleted
from streamkit.designs.domain.repository import DesignRepository
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import NotFound


class DeleteDesign:
    def __init__(self, repo: DesignRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(self, design_id: str) -> None:
        if await self._repo.get(design_id) is None:
            raise NotFound(f"No existe el diseño {design_id}")
        await self._repo.delete(design_id)
        await self._bus.publish(DesignDeleted(design_id=design_id))
