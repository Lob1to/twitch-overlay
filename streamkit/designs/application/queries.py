"""API pública de lectura del contexto Designs."""
from __future__ import annotations

from streamkit.designs.domain.design import Design
from streamkit.designs.domain.repository import DesignRepository
from streamkit.shared.domain.errors import NotFound


class DesignQueries:
    def __init__(self, repo: DesignRepository) -> None:
        self._repo = repo

    async def list(self) -> list[Design]:
        return sorted(await self._repo.list(), key=lambda d: (d.name.lower(), d.id))

    async def get(self, design_id: str) -> Design:
        design = await self._repo.get(design_id)
        if design is None:
            raise NotFound(f"No existe el diseño {design_id}")
        return design
