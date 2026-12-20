"""API pública de lectura del contexto Widgets (la usan otros módulos, p. ej. Alertas)."""
from __future__ import annotations

from streamkit.shared.domain.errors import NotFound
from streamkit.widgets.domain.repository import WidgetRepository
from streamkit.widgets.domain.widget import Widget


class WidgetQueries:
    def __init__(self, repo: WidgetRepository) -> None:
        self._repo = repo

    async def list(self) -> list[Widget]:
        return sorted(await self._repo.list(), key=lambda w: (w.z_index, w.id))

    async def get(self, widget_id: str) -> Widget:
        widget = await self._repo.get(widget_id)
        if widget is None:
            raise NotFound(f"No existe el widget {widget_id}")
        return widget
