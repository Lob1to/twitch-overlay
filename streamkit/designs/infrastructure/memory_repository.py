from __future__ import annotations

from streamkit.designs.domain.design import Design


class InMemoryDesignRepository:
    """Para tests. Guarda copias para que nadie mute el estado por accidente."""

    def __init__(self) -> None:
        self._items: dict[str, Design] = {}

    async def list(self) -> list[Design]:
        return [d.snapshot() for d in self._items.values()]

    async def get(self, design_id: str) -> Design | None:
        d = self._items.get(design_id)
        return d.snapshot() if d else None

    async def save(self, design: Design) -> None:
        self._items[design.id] = design.snapshot()

    async def delete(self, design_id: str) -> None:
        self._items.pop(design_id, None)
