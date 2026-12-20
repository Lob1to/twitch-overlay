from __future__ import annotations

from typing import Any

from streamkit.designs.domain.design import Design
from streamkit.designs.domain.events import DesignCreated
from streamkit.designs.domain.repository import DesignRepository
from streamkit.designs.domain.template import design_templates
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import ValidationError


class CreateDesign:
    """Crea un diseño en blanco, a partir de una plantilla, o a partir de un documento ya armado."""

    def __init__(self, repo: DesignRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(self, *, name: str = "", template: str | None = None,
                       document: dict[str, Any] | None = None) -> Design:
        if template:
            found = design_templates.get(template)
            if found is None:
                raise ValidationError(f"Plantilla desconocida: {template}")
            document = found.document()
            name = name or found.label
        design = Design.create(name, document)
        await self._repo.save(design)
        await self._bus.publish(DesignCreated(design=design.snapshot()))
        return design
