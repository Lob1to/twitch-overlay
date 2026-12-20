"""Capa «Imagen»: un PNG/JPG/GIF/WebP/SVG subido (p. ej. el personaje del usuario) o un icono incluido."""
from streamkit.designs.domain.layer_fields import geometry, radius, shadow, stroke
from streamkit.designs.domain.layer_type import LayerType, layer_types
from streamkit.shared.domain.fields import FieldSpec

layer_types.register(
    LayerType(
        key="image",
        label="Imagen",
        fields=(
            *geometry(width=160, height=160),
            FieldSpec("src", "Imagen", "image", "", group="Imagen"),
            FieldSpec("fit", "Ajuste", "select", "contain", group="Imagen",
                      options=(("contain", "Completa"), ("cover", "Cubrir"), ("fill", "Estirar"))),
            FieldSpec("flip_x", "Espejo horizontal", "boolean", False, group="Imagen"),
            radius(0),
            *stroke(),
            *shadow(),
        ),
    )
)
