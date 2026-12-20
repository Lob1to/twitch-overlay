"""Tipos de capa. Cada archivo de este paquete se importa solo y se registra a sí mismo.

Para un tipo nuevo: agrega `mi_tipo.py` aquí (con `layer_types.register(...)`) y su dibujo en
`static/js/design/layers/mi_tipo.js`. No hay que tocar nada más.
"""
import importlib
import pkgutil


def load_all() -> None:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")
