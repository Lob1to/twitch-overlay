"""Agregado `Design`: un lienzo con capas apiladas (la primera queda al fondo) y su comportamiento como alerta."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from streamkit.designs.domain.layer_type import layer_types
from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.fields import FieldSpec, coerce
from streamkit.shared.domain.ids import new_id

MAX_LAYERS = 200

# Ajustes del diseño en sí (no de una capa). Se validan y se dibujan en el editor igual que los campos de una capa.
SETTINGS_FIELDS: tuple[FieldSpec, ...] = (
    FieldSpec("width", "Ancho", "number", 640, min=40, max=1920, step=1, group="Lienzo", unit="px"),
    FieldSpec("height", "Alto", "number", 220, min=40, max=1080, step=1, group="Lienzo", unit="px"),
    FieldSpec("animation", "Animación", "select", "slide", group="Animación",
              options=(("slide", "Deslizar"), ("pop", "Pop"), ("fade", "Fundido"), ("none", "Ninguna"))),
    FieldSpec("duration_ms", "Duración (ms)", "number", 5000, min=1000, max=60000, step=100, group="Animación", unit="ms"),
    FieldSpec("sound", "Sonido", "audio", "", group="Sonido"),
    FieldSpec("volume", "Volumen", "number", 0.7, min=0, max=1, step=0.05, group="Sonido"),
)


def default_settings() -> dict[str, Any]:
    return {f.key: f.default for f in SETTINGS_FIELDS}


def normalize_layers(raw_layers: Any) -> list[dict[str, Any]]:
    """Valida cada capa con su tipo y garantiza ids únicos."""
    if not isinstance(raw_layers, (list, tuple)):
        raise ValidationError("'layers' debe ser una lista")
    if len(raw_layers) > MAX_LAYERS:
        raise ValidationError(f"Un diseño admite como máximo {MAX_LAYERS} capas")
    layers: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in raw_layers:
        if not isinstance(raw, dict):
            raise ValidationError("Cada capa debe ser un objeto")
        layer = layer_types.get(raw.get("type")).normalize(raw)
        if layer["id"] in seen:
            layer["id"] = new_id()
        seen.add(layer["id"])
        layers.append(layer)
    return layers


def _name(value: Any) -> str:
    text = str(value).strip()[:60]
    if not text:
        raise ValidationError("El nombre no puede estar vacío")
    return text


@dataclass
class Design:
    id: str
    name: str
    width: int = 640
    height: int = 220
    animation: str = "slide"
    duration_ms: int = 5000
    sound: str = ""
    volume: float = 0.7
    layers: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def create(cls, name: str, document: dict[str, Any] | None = None) -> "Design":
        design = cls(id=new_id(), name=_name(name or "Diseño nuevo"))
        design.apply(document or {})
        return design

    def apply(self, patch: dict[str, Any]) -> None:
        """Aplica un cambio parcial: nombre, ajustes del lienzo/animación/sonido y/o `layers` (reemplaza todas)."""
        if "name" in patch:
            self.name = _name(patch["name"])
        for spec in SETTINGS_FIELDS:
            if spec.key in patch:
                setattr(self, spec.key, coerce(spec, patch[spec.key]))
        if "layers" in patch:
            self.layers = normalize_layers(patch["layers"])

    def document(self) -> dict[str, Any]:
        """Todo lo que define al diseño salvo su identidad: es lo que se guarda y lo que se exporta."""
        return {**{f.key: getattr(self, f.key) for f in SETTINGS_FIELDS}, "layers": copy.deepcopy(self.layers)}

    def snapshot(self) -> "Design":
        return copy.deepcopy(self)
