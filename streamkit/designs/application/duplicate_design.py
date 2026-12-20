from __future__ import annotations

from streamkit.designs.application.create_design import CreateDesign
from streamkit.designs.application.queries import DesignQueries
from streamkit.designs.domain.design import Design


class DuplicateDesign:
    def __init__(self, queries: DesignQueries, create: CreateDesign) -> None:
        self._queries = queries
        self._create = create

    async def __call__(self, design_id: str) -> Design:
        original = await self._queries.get(design_id)
        return await self._create(name=f"{original.name} (copia)"[:60], document=original.document())
