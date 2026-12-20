"""Widget "Alerta": mismo estilo que la meta, pero aparece unos segundos cuando llega un evento."""
from streamkit.stream_events.domain.kinds import KINDS
from streamkit.widgets.domain.fields import FieldSpec
from streamkit.widgets.domain.widget_type import Preset, WidgetType, widget_types

_kind_options = tuple((k.key, k.label) for k in KINDS.values())

widget_types.register(
    WidgetType(
        key="alert",
        label="Alerta",
        description="Se muestra unos segundos cuando ocurre alguno de los eventos elegidos.",
        default_position=(60.0, 220.0),
        fields=(
            FieldSpec("triggers", "Se activa con", "multiselect", ["subscribe", "resub", "gift"], group="Disparo",
                      options=_kind_options),
            FieldSpec("min_amount", "Cantidad mínima", "number", 0, min=0, max=1_000_000, step=1, group="Disparo",
                      help="Ej. 100 para alertar solo cheers de 100 bits o más."),
            FieldSpec("title_template", "Título", "text", "NUEVO SUB", group="Contenido",
                      help="Variables: {user} {amount} {message} {kind}"),
            FieldSpec("message_template", "Mensaje", "textarea", "{user} se ha suscrito", group="Contenido"),
            FieldSpec("icon", "Icono", "image", "/static/icons/flame.svg", group="Contenido"),
            FieldSpec("sound", "Sonido", "audio", "", group="Contenido"),
            FieldSpec("volume", "Volumen", "number", 0.7, min=0, max=1, step=0.05, group="Contenido"),
            FieldSpec("duration_ms", "Duración (ms)", "number", 5000, min=1000, max=60000, step=100, group="Animación"),
            FieldSpec("animation", "Animación", "select", "slide", group="Animación",
                      options=(("slide", "Deslizar"), ("pop", "Pop"), ("fade", "Fundido"))),
            FieldSpec("align", "Alineación del texto", "select", "right", group="Animación",
                      options=(("right", "Derecha"), ("left", "Izquierda"))),
            FieldSpec("label_bg", "Fondo del título", "color", "#e3a9f7", group="Colores"),
            FieldSpec("label_text", "Texto del título", "color", "#2b1f55", group="Colores"),
            FieldSpec("panel_bg", "Fondo del mensaje", "color", "#25284d", group="Colores"),
            FieldSpec("panel_text", "Texto del mensaje", "color", "#ffffff", group="Colores"),
            FieldSpec("icon_bg", "Fondo del icono", "color", "#25284d", group="Colores"),
            FieldSpec("font_size", "Tamaño de texto", "number", 18, min=10, max=60, step=1, group="Estilo"),
            FieldSpec("icon_size", "Tamaño del icono", "number", 104, min=40, max=300, step=2, group="Estilo"),
        ),
        presets=(
            Preset("subs", "Alerta de subs", "Alerta de subs",
                   {"triggers": ["subscribe", "resub", "gift"], "title_template": "NUEVO SUB",
                    "message_template": "{user} se ha suscrito", "icon": "/static/icons/flame.svg",
                    "label_bg": "#c987d6"}),
            Preset("bits", "Alerta de bits", "Alerta de bits",
                   {"triggers": ["cheer"], "min_amount": 50, "title_template": "{amount} BITS",
                    "message_template": "{user}: {message}", "icon": "/static/icons/microphone.svg"}),
            Preset("follows", "Alerta de follows", "Alerta de follows",
                   {"triggers": ["follow"], "title_template": "NUEVO FOLLOW",
                    "message_template": "{user} te sigue ahora", "icon": "/static/icons/heart.svg"}),
        ),
    )
)
