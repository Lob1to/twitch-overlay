"""Cómo se ve el contexto Designs desde el WebSocket: comandos entrantes, proyecciones y estado inicial."""
from __future__ import annotations

from streamkit.designs.application.create_design import CreateDesign
from streamkit.designs.application.delete_design import DeleteDesign
from streamkit.designs.application.duplicate_design import DuplicateDesign
from streamkit.designs.application.queries import DesignQueries
from streamkit.designs.application.update_design import UpdateDesign
from streamkit.designs.domain.design import SETTINGS_FIELDS
from streamkit.designs.domain.events import DesignChanged, DesignCreated, DesignDeleted
from streamkit.designs.domain.layer_type import layer_types
from streamkit.designs.domain.template import design_templates
from streamkit.designs.presentation.serializers import design_to_dict
from streamkit.realtime.projection import project
from streamkit.shared.domain.errors import ValidationError


def _require(payload: dict, key: str):
    if key not in payload:
        raise ValidationError(f"Falta '{key}'")
    return payload[key]


def register(c, *, create: CreateDesign, update: UpdateDesign, delete: DeleteDesign,
             duplicate: DuplicateDesign, queries: DesignQueries) -> None:
    # --- comandos (admin -> servidor) ---
    async def design_create(p: dict) -> dict:
        document = {k: v for k, v in p.items() if k not in {"name", "template"}} or None
        return design_to_dict(await create(name=p.get("name", ""), template=p.get("template"), document=document))

    async def design_update(p: dict) -> dict:
        patch = {k: v for k, v in p.items() if k != "id"}
        return design_to_dict(await update(_require(p, "id"), patch))

    async def design_delete(p: dict) -> dict:
        await delete(_require(p, "id"))
        return {"id": p["id"]}

    async def design_duplicate(p: dict) -> dict:
        return design_to_dict(await duplicate(_require(p, "id")))

    c.commands.register("design.create", design_create)
    c.commands.register("design.update", design_update)
    c.commands.register("design.delete", design_delete)
    c.commands.register("design.duplicate", design_duplicate)

    # --- eventos de dominio -> mensajes (el overlay también los recibe: ve los cambios en vivo) ---
    project(c.bus, c.hub, DesignCreated, "design.created", lambda e: design_to_dict(e.design))
    project(c.bus, c.hub, DesignChanged, "design.updated", lambda e: design_to_dict(e.design))
    project(c.bus, c.hub, DesignDeleted, "design.deleted", lambda e: {"id": e.design_id})

    # --- estado inicial ---
    async def designs_snapshot() -> list[dict]:
        return [design_to_dict(d) for d in await queries.list()]

    async def layer_types_snapshot() -> dict:
        return {"types": [t.to_dict() for t in layer_types.all()],
                "settings": [f.to_dict() for f in SETTINGS_FIELDS]}

    async def templates_snapshot() -> list[dict]:
        return [t.to_dict() for t in design_templates.all()]

    c.snapshots.register("designs", designs_snapshot)
    c.snapshots.register("layer_types", layer_types_snapshot, channels=("admin",))
    c.snapshots.register("design_templates", templates_snapshot, channels=("admin",))
