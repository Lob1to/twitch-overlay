"""Capa «Rectángulo»: relleno liso o degradado, borde, esquinas redondeadas y sombra."""
from streamkit.designs.domain.layer_fields import fill, geometry, radius, shadow, stroke
from streamkit.designs.domain.layer_type import LayerType, layer_types

layer_types.register(
    LayerType(
        key="rect",
        label="Rectángulo",
        fields=(*geometry(width=260, height=110), radius(16), *fill("#25284d"), *stroke(), *shadow()),
    )
)
