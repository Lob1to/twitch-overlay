"""Widget "Meta": pill con título, contador "actual / objetivo" e icono (el diseño de la imagen)."""
from streamkit.widgets.domain.fields import FieldSpec
from streamkit.widgets.domain.widget_type import Preset, WidgetType, widget_types

ICON_MIC = "/static/icons/microphone.svg"

widget_types.register(
    WidgetType(
        key="goal_bar",
        label="Meta",
        description="Contador de una meta (bits, subs, follows...) con icono.",
        default_position=(60.0, 60.0),
        fields=(
            FieldSpec("goal_id", "Meta enlazada", "goal", "", group="Contenido", help="La meta que muestra este widget."),
            FieldSpec("title", "Título", "text", "META DE BITS", group="Contenido"),
            FieldSpec("counter_template", "Formato del contador", "text", "{current} / {target}", group="Contenido",
                      help="Variables: {current} {target} {percent}"),
            FieldSpec("complete_text", "Texto al cumplir la meta", "text", "", group="Contenido",
                      help="Opcional. Reemplaza al contador cuando se llega al objetivo (p. ej. ¡META CUMPLIDA!)."),
            FieldSpec("icon", "Icono", "image", ICON_MIC, group="Contenido"),
            FieldSpec("show_progress", "Mostrar progreso en el contador", "boolean", True, group="Contenido"),
            FieldSpec("align", "Alineación del texto", "select", "right", group="Contenido",
                      options=(("right", "Derecha"), ("left", "Izquierda"))),
            FieldSpec("label_bg", "Fondo del título", "color", "#e3a9f7", group="Colores"),
            FieldSpec("label_text", "Texto del título", "color", "#2b1f55", group="Colores"),
            FieldSpec("panel_bg", "Fondo del contador", "color", "#25284d", group="Colores"),
            FieldSpec("panel_text", "Texto del contador", "color", "#ffffff", group="Colores"),
            FieldSpec("progress_color", "Color del progreso", "color", "rgba(227,169,247,0.38)", group="Colores"),
            FieldSpec("icon_bg", "Fondo del icono", "color", "#25284d", group="Colores"),
            FieldSpec("font_size", "Tamaño de texto", "number", 18, min=10, max=60, step=1, group="Tamaños", presets=((14, "S"), (18, "M"), (24, "L"), (32, "XL")), unit="px"),
            FieldSpec("icon_size", "Tamaño del icono", "number", 104, min=40, max=300, step=2, group="Tamaños", presets=((64, "S"), (104, "M"), (144, "L"), (200, "XL")), unit="px"),
        ),
        presets=(
            Preset("bits", "Meta de bits", "Meta de bits",
                   {"title": "META DE BITS", "icon": ICON_MIC},
                   goal={"metric": "bits", "name": "Meta de bits", "target": 2000}),
            Preset("subs", "Meta de subs", "Meta de subs",
                   {"title": "META DE SUBS", "icon": "/static/icons/flame.svg", "label_bg": "#c987d6"},
                   goal={"metric": "subs", "name": "Meta de subs", "target": 100}),
            Preset("follows", "Meta de follows", "Meta de follows",
                   {"title": "META DE FOLLOWS", "icon": "/static/icons/heart.svg"},
                   goal={"metric": "follows", "name": "Meta de follows", "target": 500}),
        ),
    )
)
