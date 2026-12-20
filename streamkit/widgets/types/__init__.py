"""Tipos de widget. Cada archivo de este paquete se importa solo y se registra a sí mismo.

Para crear un tipo nuevo: agrega `mi_tipo.py` aquí (con `widget_types.register(...)`) y
`static/js/widgets/mi_tipo.js` en el frontend. No hay que tocar nada más.
"""
import importlib
import pkgutil


def load_all() -> None:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")
