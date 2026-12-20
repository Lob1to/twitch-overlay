"""Plantilla «Banner»: franja con degradado, nombre grande y mensaje."""
from streamkit.designs.domain.template import DesignTemplate, design_templates

design_templates.register(
    DesignTemplate(
        key="banner",
        label="Banner degradado",
        description="Franja ancha con degradado, nombre grande y mensaje debajo.",
        settings={"width": 720, "height": 170, "animation": "pop"},
        layers=(
            {"id": "bg", "type": "rect", "name": "Fondo", "x": 0, "y": 0, "width": 720, "height": 170, "radius": 32,
             "gradient": True, "fill": "#6c4cff", "fill_end": "#e84a9b", "fill_angle": 110,
             "shadow": True, "shadow_color": "rgba(20,10,60,0.45)", "shadow_blur": 24, "shadow_y": 8},
            {"id": "glow", "type": "ellipse", "name": "Brillo", "x": 520, "y": -60, "width": 280, "height": 280,
             "fill": "rgba(255,255,255,0.16)"},
            {"id": "kind", "type": "text", "name": "Tipo de evento", "x": 36, "y": 20, "width": 648, "height": 32,
             "text": "{kind_label}", "font_size": 22, "font_weight": "900", "color": "rgba(255,255,255,0.85)",
             "uppercase": True, "letter_spacing": 3},
            {"id": "user", "type": "text", "name": "Usuario", "x": 36, "y": 52, "width": 648, "height": 70,
             "text": "{user}", "font_size": 60, "font_weight": "900", "color": "#ffffff",
             "shadow": True, "shadow_blur": 6, "shadow_y": 3, "shadow_color": "rgba(0,0,0,0.35)"},
            {"id": "message", "type": "text", "name": "Mensaje", "x": 36, "y": 122, "width": 648, "height": 34,
             "text": "{message}", "font_size": 24, "font_weight": "700", "color": "rgba(255,255,255,0.92)"},
        ),
    )
)
