from __future__ import annotations

from typing import Any

from streamkit.designs.domain.design import Design


def design_to_dict(d: Design) -> dict[str, Any]:
    return {"id": d.id, "name": d.name, **d.document()}
