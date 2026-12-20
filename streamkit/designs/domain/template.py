"""Plantillas de diseño: puntos de partida listos para editar (`designs/templates/*.py`, una por archivo)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from streamkit.designs.domain.design import default_settings, normalize_layers


@dataclass(frozen=True)
class DesignTemplate:
    key: str
    label: str
    description: str
    settings: dict[str, Any] = field(default_factory=dict)       # ancho, alto, animación...
    layers: tuple[dict[str, Any], ...] = ()                       # de abajo hacia arriba; los ids pueden ser fijos

    def document(self) -> dict[str, Any]:
        return {**default_settings(), **self.settings, "layers": normalize_layers(list(self.layers))}

    def to_dict(self) -> dict[str, Any]:
        return {"key": self.key, "label": self.label, "description": self.description, "document": self.document()}


class TemplateRegistry:
    def __init__(self) -> None:
        self._items: dict[str, DesignTemplate] = {}

    def register(self, template: DesignTemplate) -> DesignTemplate:
        self._items[template.key] = template
        return template

    def get(self, key: str) -> DesignTemplate | None:
        return self._items.get(key)

    def all(self) -> list[DesignTemplate]:
        return list(self._items.values())


design_templates = TemplateRegistry()
