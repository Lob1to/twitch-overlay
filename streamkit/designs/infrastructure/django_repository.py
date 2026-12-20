from __future__ import annotations

from asgiref.sync import sync_to_async

from streamkit.designs.domain.design import Design
from streamkit.designs.infrastructure.django_app.models import DesignRecord


def _to_domain(r: DesignRecord) -> Design:
    design = Design(id=r.id, name=r.name)
    design.apply(r.document or {})      # normaliza también lo guardado por versiones anteriores
    return design


class DjangoDesignRepository:
    """Adaptador de persistencia: traduce entre el agregado Design y el modelo de Django."""

    @sync_to_async
    def list(self) -> list[Design]:
        return [_to_domain(r) for r in DesignRecord.objects.all()]

    @sync_to_async
    def get(self, design_id: str) -> Design | None:
        r = DesignRecord.objects.filter(pk=design_id).first()
        return _to_domain(r) if r else None

    @sync_to_async
    def _save(self, d: Design) -> None:
        DesignRecord.objects.update_or_create(id=d.id, defaults={"name": d.name, "document": d.document()})

    async def save(self, design: Design) -> None:
        await self._save(design)

    @sync_to_async
    def delete(self, design_id: str) -> None:
        DesignRecord.objects.filter(pk=design_id).delete()
