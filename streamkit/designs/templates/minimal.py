"""Plantilla «Solo texto»: nombre con contorno y sombra, sin fondo (ideal sobre el juego)."""
from streamkit.designs.domain.template import DesignTemplate, design_templates

design_templates.register(
    DesignTemplate(
        key="minimal",
        label="Solo texto",
        description="Sin fondo: nombre grande con contorno y sombra.",
        settings={"width": 640, "height": 150, "animation": "fade"},
        layers=(
            {"id": "user", "type": "text", "name": "Usuario", "x": 0, "y": 14, "width": 640, "height": 80,
             "text": "{user}", "font_size": 68, "font_weight": "900", "color": "#ffffff", "align": "center",
             "outline_width": 5, "outline_color": "#1b1038",
             "shadow": True, "shadow_blur": 10, "shadow_y": 6, "shadow_color": "rgba(0,0,0,0.5)"},
            {"id": "kind", "type": "text", "name": "Tipo de evento", "x": 0, "y": 96, "width": 640, "height": 40,
             "text": "{kind_label}", "font_size": 28, "font_weight": "900", "color": "#e3a9f7", "align": "center",
             "uppercase": True, "letter_spacing": 4, "outline_width": 3, "outline_color": "#1b1038"},
        ),
    )
)
