"""Descripción de campos configurables (de un widget, de una capa de diseño...).

Un `FieldSpec` sirve para tres cosas a la vez: validar en el backend, documentar el tipo y
que el panel admin dibuje el formulario solo. Para un tipo de campo nuevo: agrega un coercer
aquí y un editor en `static/js/admin/fields/`.

Vive en `shared` porque lo usan varios contextos (widgets y designs).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

from streamkit.shared.domain.errors import ValidationError

_COLOR = re.compile(r"^(#[0-9a-fA-F]{3,8}|rgba?\([^)]{3,40}\)|transparent)$")


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    kind: str                                   # text|textarea|number|boolean|color|select|multiselect|image|audio|goal|design
    default: Any = None
    options: tuple[tuple[str, str], ...] = ()   # (valor, etiqueta) para select/multiselect
    min: float | None = None
    max: float | None = None
    step: float | None = None
    help: str = ""
    group: str = "General"
    when: tuple[str, Any] | None = None         # (otro_campo, valor): el campo solo se muestra/aplica si coincide
    unit: str = ""                              # «px», «ms», «°»...: se muestra junto al número en el panel
    presets: tuple[tuple[float, str], ...] = () # (valor, etiqueta) para números: atajos tipo «S / M / L» en el panel

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key, "label": self.label, "kind": self.kind, "default": self.default,
            "options": [{"value": v, "label": l} for v, l in self.options],
            "min": self.min, "max": self.max, "step": self.step, "help": self.help, "group": self.group,
            "when": {"key": self.when[0], "value": self.when[1]} if self.when else None,
            "unit": self.unit,
            "presets": [{"value": v, "label": l} for v, l in self.presets],
        }


def _text(spec: FieldSpec, value: Any, limit: int = 200) -> str:
    if value is None:
        return ""
    if not isinstance(value, (str, int, float)):
        raise ValidationError(f"'{spec.label}' debe ser texto")
    return str(value)[:limit]


def _number(spec: FieldSpec, value: Any) -> float | int:
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{spec.label}' debe ser un número") from None
    if num != num or num in (float("inf"), float("-inf")):
        raise ValidationError(f"'{spec.label}' no es válido")
    if spec.min is not None:
        num = max(spec.min, num)
    if spec.max is not None:
        num = min(spec.max, num)
    return int(num) if num == int(num) and (spec.step is None or float(spec.step) >= 1) else num


def _boolean(spec: FieldSpec, value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _color(spec: FieldSpec, value: Any) -> str:
    text = _text(spec, value, 60).strip()
    if not _COLOR.match(text):
        raise ValidationError(f"'{spec.label}' debe ser un color (#rrggbb, rgb() o rgba())")
    return text


def _select(spec: FieldSpec, value: Any) -> str:
    text = _text(spec, value, 80)
    if text not in {v for v, _ in spec.options}:
        raise ValidationError(f"Opción inválida para '{spec.label}': {text}")
    return text


def _multiselect(spec: FieldSpec, value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        raise ValidationError(f"'{spec.label}' debe ser una lista")
    allowed = {v for v, _ in spec.options}
    return [str(v) for v in value if str(v) in allowed]


def _url(spec: FieldSpec, value: Any) -> str:
    text = _text(spec, value, 300).strip()
    if text and not (text.startswith("/") or text.startswith("https://") or text.startswith("http://")):
        raise ValidationError(f"'{spec.label}' debe ser una ruta (/media/..) o una URL http(s)")
    if text.lower().startswith(("javascript:", "data:text")):
        raise ValidationError(f"'{spec.label}' no es válido")
    return text


COERCERS: dict[str, Callable[[FieldSpec, Any], Any]] = {
    "text": lambda s, v: _text(s, v, 200),
    "textarea": lambda s, v: _text(s, v, 600),
    "number": _number,
    "boolean": _boolean,
    "color": _color,
    "select": _select,
    "multiselect": _multiselect,
    "image": _url,
    "audio": _url,
    "goal": lambda s, v: _text(s, v, 40),
    "design": lambda s, v: _text(s, v, 40),
}


def coerce(spec: FieldSpec, value: Any) -> Any:
    try:
        return COERCERS[spec.kind](spec, value)
    except KeyError:
        raise ValidationError(f"Tipo de campo sin coercer: {spec.kind}") from None
