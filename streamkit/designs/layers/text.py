"""Capa «Texto»: admite variables ({user}, {amount}, {message}...) y se reduce sola si no cabe."""
from streamkit.designs.domain.layer_fields import geometry, shadow
from streamkit.designs.domain.layer_type import LayerType, layer_types
from streamkit.shared.domain.fields import FieldSpec

FONTS = (("nunito", "Nunito (incluida)"), ("sans", "Sans-serif del sistema"), ("serif", "Serif"),
         ("mono", "Monoespaciada"), ("display", "Impacto / titulares"))
WEIGHTS = (("400", "Normal"), ("700", "Negrita"), ("800", "Extra negrita"), ("900", "Black"))

layer_types.register(
    LayerType(
        key="text",
        label="Texto",
        fields=(
            *geometry(width=320, height=48),
            FieldSpec("text", "Texto", "textarea", "{user}", group="Texto"),
            FieldSpec("font", "Fuente", "select", "nunito", group="Texto", options=FONTS),
            FieldSpec("font_size", "Tamaño", "number", 28, min=6, max=400, step=1, group="Texto", unit="px",
                      presets=((16, "S"), (28, "M"), (48, "L"), (72, "XL"))),
            FieldSpec("font_weight", "Grosor", "select", "800", group="Texto", options=WEIGHTS),
            FieldSpec("color", "Color", "color", "#ffffff", group="Texto"),
            FieldSpec("align", "Alineación", "select", "left", group="Texto",
                      options=(("left", "Izquierda"), ("center", "Centro"), ("right", "Derecha"))),
            FieldSpec("valign", "Vertical", "select", "middle", group="Texto",
                      options=(("top", "Arriba"), ("middle", "Centro"), ("bottom", "Abajo"))),
            FieldSpec("line_height", "Interlineado", "number", 1.15, min=0.7, max=3, step=0.05, group="Texto"),
            FieldSpec("letter_spacing", "Espaciado", "number", 0, min=-5, max=40, step=0.5, group="Texto", unit="px"),
            FieldSpec("uppercase", "Mayúsculas", "boolean", False, group="Texto"),
            FieldSpec("italic", "Cursiva", "boolean", False, group="Texto"),
            FieldSpec("overflow", "Si no cabe", "select", "shrink", group="Texto",
                      options=(("shrink", "Reducir el texto"), ("clip", "Recortar")),
                      help="«Reducir» achica la letra para que un nombre largo siga cabiendo en su caja."),
            FieldSpec("outline_width", "Contorno", "number", 0, min=0, max=20, step=0.5, group="Contorno", unit="px"),
            FieldSpec("outline_color", "Color del contorno", "color", "#000000", group="Contorno"),
            *shadow(),
        ),
    )
)
