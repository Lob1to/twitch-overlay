"""Cómo se ve el contexto Widgets desde el WebSocket: comandos entrantes y proyecciones salientes."""
from __future__ import annotations

from streamkit.realtime.projection import project
from streamkit.shared.domain.errors import ValidationError
from streamkit.widgets.application.create_widget import CreateWidget
from streamkit.widgets.application.delete_widget import DeleteWidget
from streamkit.widgets.application.move_widget import MoveWidget
from streamkit.widgets.application.queries import WidgetQueries
from streamkit.widgets.application.update_widget import UpdateWidget
from streamkit.widgets.domain.events import WidgetChanged, WidgetCreated, WidgetDeleted
from streamkit.widgets.domain.widget_type import widget_types
from streamkit.widgets.presentation.serializers import widget_to_dict


def _require(payload: dict, key: str):
    if key not in payload:
        raise ValidationError(f"Falta '{key}'")
    return payload[key]


def register(c, *, create: CreateWidget, update: UpdateWidget, move: MoveWidget,
             delete: DeleteWidget, queries: WidgetQueries) -> None:
    # --- comandos (admin -> servidor) ---
    async def widget_create(p: dict) -> dict:
        w = await create(_require(p, "type"), name=p.get("name", ""), x=p.get("x"), y=p.get("y"), config=p.get("config"))
        return widget_to_dict(w)

    async def widget_update(p: dict) -> dict:
        patch = {k: v for k, v in p.items() if k != "id"}
        return widget_to_dict(await update(_require(p, "id"), patch))

    async def widget_move(p: dict) -> dict:
        w = await move(_require(p, "id"), _require(p, "x"), _require(p, "y"), commit=bool(p.get("commit", True)))
        return {"id": w.id, "x": w.x, "y": w.y}

    async def widget_delete(p: dict) -> dict:
        await delete(_require(p, "id"))
        return {"id": p["id"]}

    c.commands.register("widget.create", widget_create)
    c.commands.register("widget.update", widget_update)
    c.commands.register("widget.move", widget_move)
    c.commands.register("widget.delete", widget_delete)

    # --- eventos de dominio -> mensajes ---
    project(c.bus, c.hub, WidgetCreated, "widget.created", lambda e: widget_to_dict(e.widget))
    project(c.bus, c.hub, WidgetChanged, "widget.updated", lambda e: widget_to_dict(e.widget))
    project(c.bus, c.hub, WidgetDeleted, "widget.deleted", lambda e: {"id": e.widget_id})

    # --- estado inicial ---
    async def widgets_snapshot() -> list[dict]:
        return [widget_to_dict(w) for w in await queries.list()]

    async def types_snapshot() -> list[dict]:
        return [t.to_dict() for t in widget_types.all()]

    c.snapshots.register("widgets", widgets_snapshot)
    c.snapshots.register("widget_types", types_snapshot)
