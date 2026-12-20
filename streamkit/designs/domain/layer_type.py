"""Tipos de capa de un diseño (rectángulo, elipse, texto, imagen...) y su registro.

Mismo patrón que los tipos de widget: un archivo por tipo en `designs/layers/` que se registra solo.
Una capa es un dict plano `{id, type, ...campos}`; el tipo describe sus campos con `FieldSpec`,
y eso valida en el backend y dibuja el panel de propiedades del editor.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.fields import FieldSpec, coerce
from streamkit.shared.domain.ids import new_id

_LAYER_ID = re.compile(r"^[A-Za-z0-9_-]{1,24}$")
ASSET_KINDS = ("image", "audio")   # campos que apuntan a un archivo subido


@dataclass(frozen=True)
class LayerType:
    key: str
    label: str
    fields: tuple[FieldSpec, ...]

    def defaults(self) -> dict[str, Any]:
        return {f.key: f.default for f in self.fields}

    def normalize(self, raw: dict[str, Any]) -> dict[str, Any]:
        """Completa con defaults, valida cada campo, descarta claves desconocidas y asegura un `id` válido."""
        if not isinstance(raw, dict):
            raise ValidationError("Cada capa debe ser un objeto")
        layer_id = raw.get("id")
        out: dict[str, Any] = {
            "id": layer_id if isinstance(layer_id, str) and _LAYER_ID.match(layer_id) else new_id(),
            "type": self.key,
        }
        for spec in self.fields:
            out[spec.key] = coerce(spec, raw[spec.key] if spec.key in raw else spec.default)
        return out

    def asset_keys(self) -> tuple[str, ...]:
        return tuple(f.key for f in self.fields if f.kind in ASSET_KINDS)

    def to_dict(self) -> dict[str, Any]:
        return {"key": self.key, "label": self.label, "fields": [f.to_dict() for f in self.fields]}


class LayerTypeRegistry:
    def __init__(self) -> None:
        self._types: dict[str, LayerType] = {}

    def register(self, layer_type: LayerType) -> LayerType:
        self._types[layer_type.key] = layer_type
        return layer_type

    def get(self, key: Any) -> LayerType:
        try:
            return self._types[key]
        except (KeyError, TypeError):
            raise ValidationError(f"Tipo de capa desconocido: {key}") from None

    def all(self) -> list[LayerType]:
        return list(self._types.values())


layer_types = LayerTypeRegistry()
