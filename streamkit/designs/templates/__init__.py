"""Plantillas de diseño. Cada archivo de este paquete se importa solo y se registra a sí mismo.

Para una plantilla nueva: agrega `mi_plantilla.py` aquí con `design_templates.register(DesignTemplate(...))`.
Las capas van de abajo hacia arriba; sus ids pueden ser fijos (solo deben ser únicos dentro de la plantilla).
"""
import importlib
import pkgutil


def load_all() -> None:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")
