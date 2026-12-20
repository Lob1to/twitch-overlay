from __future__ import annotations

from asgiref.sync import sync_to_async

from streamkit.widgets.domain.widget import Widget
from streamkit.widgets.infrastructure.django_app.models import WidgetRecord


def _to_domain(r: WidgetRecord) -> Widget:
    return Widget(id=r.id, type=r.type, name=r.name, x=r.x, y=r.y, scale=r.scale,
                  z_index=r.z_index, visible=r.visible, config=r.config or {})


class DjangoWidgetRepository:
    """Adaptador de persistencia: traduce entre el agregado Widget y el modelo de Django."""

    @sync_to_async
    def list(self) -> list[Widget]:
        return [_to_domain(r) for r in WidgetRecord.objects.all()]

    @sync_to_async
    def get(self, widget_id: str) -> Widget | None:
        r = WidgetRecord.objects.filter(pk=widget_id).first()
        return _to_domain(r) if r else None

    @sync_to_async
    def _save(self, w: Widget) -> None:
        WidgetRecord.objects.update_or_create(
            id=w.id,
            defaults=dict(type=w.type, name=w.name, x=w.x, y=w.y, scale=w.scale,
                          z_index=w.z_index, visible=w.visible, config=w.config),
        )

    async def save(self, widget: Widget, *, persist: bool = True) -> None:
        await self._save(widget)

    @sync_to_async
    def delete(self, widget_id: str) -> None:
        WidgetRecord.objects.filter(pk=widget_id).delete()
