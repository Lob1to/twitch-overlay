from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from streamkit.shared.domain.errors import ValidationError
from streamkit.widgets.domain.fields import FieldSpec, coerce


@dataclass(frozen=True)
class Preset:
    """Atajo del menú "Agregar": un tipo con valores iniciales (y opcionalmente una meta nueva)."""

    key: str
    label: str
    name: str
    config: dict[str, Any] = field(default_factory=dict)
    goal: dict[str, Any] | None = None   # {"metric": "bits", "name": "...", "target": 2000}: el admin la crea primero


@dataclass(frozen=True)
class WidgetType:
    key: str
    label: str
    description: str
    fields: tuple[FieldSpec, ...]
    default_position: tuple[float, float] = (60.0, 60.0)
    presets: tuple[Preset, ...] = ()

    def defaults(self) -> dict[str, Any]:
        return {f.key: f.default for f in self.fields}

    def normalize(self, config: dict[str, Any]) -> dict[str, Any]:
        """Completa con defaults, valida cada campo y descarta claves desconocidas."""
        if not isinstance(config, dict):
            raise ValidationError("config debe ser un objeto")
        out: dict[str, Any] = {}
        for spec in self.fields:
            out[spec.key] = coerce(spec, config[spec.key] if spec.key in config else spec.default)
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "description": self.description,
            "fields": [f.to_dict() for f in self.fields],
            "default_position": list(self.default_position),
            "presets": [
                {"key": p.key, "label": p.label, "name": p.name, "config": p.config, "goal": p.goal}
                for p in self.presets
            ],
        }


class WidgetTypeRegistry:
    def __init__(self) -> None:
        self._types: dict[str, WidgetType] = {}

    def register(self, widget_type: WidgetType) -> WidgetType:
        self._types[widget_type.key] = widget_type
        return widget_type

    def get(self, key: str) -> WidgetType:
        try:
            return self._types[key]
        except KeyError:
            raise ValidationError(f"Tipo de widget desconocido: {key}") from None

    def all(self) -> list[WidgetType]:
        return list(self._types.values())


widget_types = WidgetTypeRegistry()
