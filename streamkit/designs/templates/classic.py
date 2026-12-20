"""Plantilla «Clásica»: la píldora con título e icono de las alertas de siempre, ahora editable capa por capa."""
from streamkit.designs.domain.template import DesignTemplate, design_templates

SHADOW = {"shadow": True, "shadow_color": "rgba(24,16,56,0.30)", "shadow_blur": 14, "shadow_y": 4}

design_templates.register(
    DesignTemplate(
        key="classic",
        label="Clásica (píldora)",
        description="Título, mensaje e icono: el estilo de las alertas actuales.",
        settings={"width": 620, "height": 120, "animation": "slide"},
        layers=(
            {"id": "panel", "type": "rect", "name": "Panel del mensaje", "x": 40, "y": 56, "width": 450, "height": 54,
             "radius": 999, "fill": "#25284d", **SHADOW},
            {"id": "label", "type": "rect", "name": "Píldora del título", "x": 150, "y": 8, "width": 340, "height": 40,
             "radius": 999, "fill": "#e3a9f7", **SHADOW},
            {"id": "label_text", "type": "text", "name": "Título", "x": 150, "y": 8, "width": 340, "height": 40,
             "text": "{kind_label}", "font_size": 22, "font_weight": "900", "color": "#2b1f55", "align": "center",
             "uppercase": True, "letter_spacing": 0.7},
            {"id": "message_text", "type": "text", "name": "Mensaje", "x": 64, "y": 56, "width": 402, "height": 54,
             "text": "{user}", "font_size": 26, "font_weight": "800", "color": "#ffffff", "align": "center"},
            {"id": "icon_bg", "type": "rect", "name": "Fondo del icono", "x": 506, "y": 8, "width": 104, "height": 104,
             "radius": 23, "fill": "#25284d", **SHADOW},
            {"id": "icon", "type": "image", "name": "Icono", "x": 530, "y": 32, "width": 56, "height": 56,
             "src": "/static/icons/star.svg"},
        ),
    )
)
