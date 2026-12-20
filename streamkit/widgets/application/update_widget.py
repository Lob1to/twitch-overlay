from __future__ import annotations

from typing import Any

from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import NotFound
from streamkit.widgets.domain.events import WidgetChanged
from streamkit.widgets.domain.repository import WidgetRepository
from streamkit.widgets.domain.widget import Widget
from streamkit.widgets.domain.widget_type import widget_types


class UpdateWidget:
    """Cambia propiedades del widget. `config` es parcial: solo se pisan las claves enviadas."""

    def __init__(self, repo: WidgetRepository, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def __call__(self, widget_id: str, patch: dict[str, Any]) -> Widget:
        widget = await self._repo.get(widget_id)
        if widget is None:
            raise NotFound(f"No existe el widget {widget_id}")
        # Se trabaja sobre una copia: si algo falla a la mitad no queda un widget a medias.
        draft = widget.snapshot()
        if "name" in patch:
            draft.rename(patch["name"])
        if "x" in patch or "y" in patch:
            draft.move_to(patch.get("x", draft.x), patch.get("y", draft.y))
        if "scale" in patch:
            draft.set_scale(patch["scale"])
        if "z_index" in patch:
            draft.set_z_index(patch["z_index"])
        if "visible" in patch:
            draft.visible = bool(patch["visible"])
        if "config" in patch:
            wtype = widget_types.get(draft.type)
            draft.config = wtype.normalize({**draft.config, **(patch["config"] or {})})
        await self._repo.save(draft)
        await self._bus.publish(WidgetChanged(widget=draft.snapshot()))
        return draft
