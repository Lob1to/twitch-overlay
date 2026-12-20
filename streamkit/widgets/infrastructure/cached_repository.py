from __future__ import annotations

from streamkit.widgets.domain.repository import WidgetRepository
from streamkit.widgets.domain.widget import Widget
from streamkit.widgets.infrastructure.memory_repository import InMemoryWidgetRepository


class CachedWidgetRepository:
    """Lecturas desde memoria; escrituras a la base solo cuando `persist=True`.

    Así arrastrar un widget (decenas de movimientos por segundo) no golpea la base de datos.
    """

    def __init__(self, inner: WidgetRepository) -> None:
        self._inner = inner
        self._cache = InMemoryWidgetRepository()

    async def load(self) -> None:
        for widget in await self._inner.list():
            await self._cache.save(widget)

    async def list(self) -> list[Widget]:
        return await self._cache.list()

    async def get(self, widget_id: str) -> Widget | None:
        return await self._cache.get(widget_id)

    async def save(self, widget: Widget, *, persist: bool = True) -> None:
        await self._cache.save(widget)
        if persist:
            await self._inner.save(widget)

    async def delete(self, widget_id: str) -> None:
        await self._cache.delete(widget_id)
        await self._inner.delete(widget_id)
