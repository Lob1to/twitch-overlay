"""Datos de ejemplo la primera vez que se arranca (solo si no hay nada creado)."""
from __future__ import annotations

import logging

log = logging.getLogger("streamkit.seed")

MIC = "/static/icons/microphone.svg"
FLAME = "/static/icons/flame.svg"


async def seed_demo(c) -> None:
    widgets = c.require("widgets.queries")
    goals = c.require("goals.queries")
    if await widgets.list() or await goals.list():
        return
    create_goal, create_widget = c.require("goals.create"), c.require("widgets.create")

    bits = await create_goal("Meta de bits", "bits", 2000)
    subs = await create_goal("Meta de subs", "subs", 100)

    await create_widget("goal_bar", name="Meta de subs", x=60, y=60,
                        config={"goal_id": subs.id, "title": "META DE SUBS", "icon": FLAME, "label_bg": "#c987d6"})
    await create_widget("goal_bar", name="Meta de bits", x=60, y=200,
                        config={"goal_id": bits.id, "title": "META DE BITS", "icon": MIC})
    await create_widget("alert", name="Alerta de subs", x=60, y=360,
                        config={"triggers": ["subscribe", "resub", "gift"], "title_template": "NUEVO SUB",
                                "message_template": "{user} se ha suscrito", "icon": FLAME, "label_bg": "#c987d6"})
    await create_widget("alert", name="Alerta de bits", x=60, y=500,
                        config={"triggers": ["cheer"], "min_amount": 50, "title_template": "{amount} BITS",
                                "message_template": "{user}: {message}", "icon": MIC})
    log.info("datos de ejemplo creados")
