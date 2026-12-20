from __future__ import annotations

import logging

from streamkit.designs.domain.events import DesignDeleted
from streamkit.widgets.application.queries import WidgetQueries
from streamkit.widgets.application.update_widget import UpdateWidget

log = logging.getLogger("streamkit.alerts")


class DetachDeletedDesign:
    """Si se borra un diseño, las alertas que lo usaban vuelven a la tarjeta clásica (no quedan apuntando a nada)."""

    def __init__(self, widgets: WidgetQueries, update: UpdateWidget) -> None:
        self._widgets = widgets
        self._update = update

    async def __call__(self, event: DesignDeleted) -> None:
        for widget in await self._widgets.list():
            if widget.type == "alert" and widget.config.get("design_id") == event.design_id:
                log.info("alerta '%s': su diseño fue eliminado, vuelve a la tarjeta clásica", widget.name)
                await self._update(widget.id, {"config": {"design_id": ""}})
