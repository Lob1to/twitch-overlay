"""Widget libre para colocar texto o una imagen en el overlay."""
from streamkit.widgets.domain.fields import FieldSpec
from streamkit.widgets.domain.widget_type import Preset, WidgetType, widget_types

widget_types.register(
    WidgetType(
        key="custom",
        label="Personalizado",
        description="Agrega texto propio o una imagen al overlay.",
        default_position=(80.0, 80.0),
        fields=(
            FieldSpec("mode", "Contenido", "select", "text", group="Contenido",
                      options=(("text", "Texto"), ("image", "Imagen"))),
            FieldSpec("text", "Texto", "textarea", "Escribe tu texto", group="Contenido"),
            FieldSpec("image", "Imagen", "image", "", group="Contenido"),
            FieldSpec("text_color", "Color del texto", "color", "#ffffff", group="Estilo"),
            FieldSpec("font_size", "Tamaño del texto", "number", 48, min=8, max=240, step=1, group="Estilo", unit="px"),
            FieldSpec("image_width", "Ancho de imagen (px)", "number", 320, min=16, max=1920, step=8, group="Estilo", unit="px"),
            FieldSpec("image_height", "Alto de imagen (px)", "number", 240, min=16, max=1080, step=8, group="Estilo", unit="px"),
        ),
        presets=(
            Preset("text", "Texto personalizado", "Texto personalizado", {"mode": "text"}),
            Preset("image", "Imagen personalizada", "Imagen personalizada", {"mode": "image"}),
        ),
    )
)
