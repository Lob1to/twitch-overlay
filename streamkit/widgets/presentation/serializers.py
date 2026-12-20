from __future__ import annotations

from typing import Any

from streamkit.widgets.domain.widget import Widget


def widget_to_dict(w: Widget) -> dict[str, Any]:
    return {
        "id": w.id, "type": w.type, "name": w.name,
        "x": w.x, "y": w.y, "scale": w.scale, "z_index": w.z_index,
        "visible": w.visible, "config": w.config,
    }
