"""Plantillas con {variables}. Sustitución simple (nada de str.format: evita acceso a atributos)."""
import re

_VAR = re.compile(r"\{(\w+)\}")


def render_template(template: str, values: dict[str, object]) -> str:
    return _VAR.sub(lambda m: str(values.get(m.group(1), m.group(0))), template or "")
