"""Capa «Elipse» (círculo si el ancho y el alto son iguales)."""
from streamkit.designs.domain.layer_fields import fill, geometry, shadow, stroke
from streamkit.designs.domain.layer_type import LayerType, layer_types

layer_types.register(
    LayerType(
        key="ellipse",
        label="Elipse",
        fields=(*geometry(width=140, height=140), *fill("#e3a9f7"), *stroke(), *shadow()),
    )
)
