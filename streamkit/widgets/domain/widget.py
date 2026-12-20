from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.ids import new_id

STAGE_W, STAGE_H = 1920, 1080
MIN_SCALE, MAX_SCALE = 0.1, 6.0


def _num(value: Any, label: str, lo: float, hi: float) -> float:
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} debe ser un número") from None
    if n != n:
        raise ValidationError(f"{label} no es válido")
    return max(lo, min(hi, n))


@dataclass
class Widget:
    """Elemento colocable en el escenario 1920x1080. `config` lo valida su WidgetType."""

    id: str
    type: str
    name: str
    x: float = 60.0
    y: float = 60.0
    scale: float = 1.0
    z_index: int = 0
    visible: bool = True
    config: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, type_: str, name: str, x: float, y: float, config: dict[str, Any]) -> "Widget":
        w = cls(id=new_id(), type=type_, name=name.strip()[:60] or type_, config=config)
        w.move_to(x, y)
        return w

    def move_to(self, x: Any, y: Any) -> None:
        self.x = round(_num(x, "x", -STAGE_W, STAGE_W * 2), 1)
        self.y = round(_num(y, "y", -STAGE_H, STAGE_H * 2), 1)

    def set_scale(self, scale: Any) -> None:
        self.scale = round(_num(scale, "scale", MIN_SCALE, MAX_SCALE), 3)

    def set_z_index(self, z: Any) -> None:
        self.z_index = int(_num(z, "z_index", -100, 1000))

    def rename(self, name: Any) -> None:
        text = str(name).strip()[:60]
        if not text:
            raise ValidationError("El nombre no puede estar vacío")
        self.name = text

    def snapshot(self) -> "Widget":
        return copy.deepcopy(self)
