"""Plantilla «Personaje»: tarjeta con un personaje que sobresale por arriba (cambia la imagen por la tuya)."""
from streamkit.designs.domain.template import DesignTemplate, design_templates

design_templates.register(
    DesignTemplate(
        key="character",
        label="Tarjeta con personaje",
        description="Imagen grande a la izquierda que sobresale de la tarjeta. Cámbiala por el personaje.",
        settings={"width": 740, "height": 250, "animation": "pop"},
        layers=(
            {"id": "card", "type": "rect", "name": "Tarjeta", "x": 70, "y": 60, "width": 670, "height": 170,
             "radius": 30, "fill": "#1f2140", "stroke_width": 4, "stroke_color": "#e3a9f7",
             "shadow": True, "shadow_color": "rgba(0,0,0,0.5)", "shadow_blur": 22, "shadow_y": 8},
            {"id": "halo", "type": "ellipse", "name": "Halo", "x": 0, "y": 40, "width": 200, "height": 200,
             "gradient": True, "fill": "#e3a9f7", "fill_end": "#6c4cff", "fill_angle": 135},
            {"id": "character", "type": "image", "name": "Personaje (cámbiame)", "x": 6, "y": 0, "width": 188,
             "height": 236, "src": "/static/icons/star.svg", "fit": "contain",
             "shadow": True, "shadow_blur": 10, "shadow_y": 6},
            {"id": "kind", "type": "text", "name": "Tipo de evento", "x": 226, "y": 84, "width": 484, "height": 30,
             "text": "{kind_label}", "font_size": 20, "font_weight": "900", "color": "#e3a9f7",
             "uppercase": True, "letter_spacing": 2.5},
            {"id": "user", "type": "text", "name": "Usuario", "x": 226, "y": 112, "width": 484, "height": 58,
             "text": "{user}", "font_size": 46, "font_weight": "900", "color": "#ffffff"},
            {"id": "message", "type": "text", "name": "Mensaje", "x": 226, "y": 172, "width": 484, "height": 40,
             "text": "{message}", "font_size": 22, "font_weight": "700", "color": "#c9cbf0", "valign": "top"},
        ),
    )
)
