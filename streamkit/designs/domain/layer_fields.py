"""Bloques de campos que comparten los tipos de capa (posición, relleno, borde, sombra).

Cada tipo de capa (`designs/layers/*.py`) arma su lista de campos combinando estos bloques con los suyos.
"""
from __future__ import annotations

from typing import Any

from streamkit.shared.domain.fields import FieldSpec

POSITION_MIN, POSITION_MAX = -2000, 4000
SIZE_MAX = 4000

# Estas claves las edita el panel con un control propio de "posición y tamaño" (no con un formulario genérico).
GEOMETRY_KEYS = ("x", "y", "width", "height", "rotation")


def geometry(**defaults: Any) -> tuple[FieldSpec, ...]:
    """Nombre, posición, tamaño, rotación, opacidad y estado. `defaults` ajusta valores iniciales (width=240...)."""
    d = lambda key, fallback: defaults.get(key, fallback)  # noqa: E731
    return (
        FieldSpec("name", "Nombre", "text", d("name", ""), group="Capa"),
        FieldSpec("x", "X", "number", d("x", 0), min=POSITION_MIN, max=POSITION_MAX, step=1, group="Posición", unit="px"),
        FieldSpec("y", "Y", "number", d("y", 0), min=POSITION_MIN, max=POSITION_MAX, step=1, group="Posición", unit="px"),
        FieldSpec("width", "Ancho", "number", d("width", 200), min=1, max=SIZE_MAX, step=1, group="Posición", unit="px"),
        FieldSpec("height", "Alto", "number", d("height", 100), min=1, max=SIZE_MAX, step=1, group="Posición", unit="px"),
        FieldSpec("rotation", "Rotación", "number", d("rotation", 0), min=-360, max=360, step=1, group="Posición", unit="°"),
        FieldSpec("opacity", "Opacidad", "number", 1, min=0, max=1, step=0.01, group="Apariencia"),
        FieldSpec("visible", "Visible", "boolean", True, group="Capa"),
        FieldSpec("locked", "Bloqueada", "boolean", False, group="Capa"),
    )


def fill(color: str = "#7c5cff") -> tuple[FieldSpec, ...]:
    """Relleno liso o degradado lineal de dos colores."""
    return (
        FieldSpec("fill", "Color", "color", color, group="Relleno"),
        FieldSpec("gradient", "Degradado", "boolean", False, group="Relleno"),
        FieldSpec("fill_end", "Color final", "color", "#e3a9f7", group="Relleno", when=("gradient", True)),
        FieldSpec("fill_angle", "Ángulo", "number", 90, min=0, max=360, step=1, group="Relleno", when=("gradient", True)),
    )


def stroke() -> tuple[FieldSpec, ...]:
    return (
        FieldSpec("stroke_width", "Grosor", "number", 0, min=0, max=80, step=1, group="Borde", unit="px"),
        FieldSpec("stroke_color", "Color", "color", "#ffffff", group="Borde"),
    )


def radius(default: float = 0) -> FieldSpec:
    return FieldSpec("radius", "Redondeo", "number", default, min=0, max=2000, step=1, group="Apariencia",
                     help="Radio de las esquinas en píxeles. Un valor muy alto da forma de píldora.", unit="px")


def shadow() -> tuple[FieldSpec, ...]:
    """Sombra proyectada (sigue la forma real: también en texto e imágenes con transparencia)."""
    return (
        FieldSpec("shadow", "Sombra", "boolean", False, group="Sombra"),
        FieldSpec("shadow_color", "Color", "color", "rgba(0,0,0,0.45)", group="Sombra", when=("shadow", True)),
        FieldSpec("shadow_blur", "Desenfoque", "number", 12, min=0, max=100, step=1, group="Sombra", when=("shadow", True), unit="px"),
        FieldSpec("shadow_x", "Desplazamiento X", "number", 0, min=-100, max=100, step=1, group="Sombra", when=("shadow", True), unit="px"),
        FieldSpec("shadow_y", "Desplazamiento Y", "number", 4, min=-100, max=100, step=1, group="Sombra", when=("shadow", True), unit="px"),
    )
