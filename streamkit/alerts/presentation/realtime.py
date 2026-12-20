from __future__ import annotations

from streamkit.alerts.application.play_test_alert import PlayTestAlert
from streamkit.alerts.domain.events import AlertTriggered
from streamkit.alerts.domain.variables import VARIABLES
from streamkit.realtime.projection import project
from streamkit.shared.domain.errors import ValidationError


def register(c, *, test_alert: PlayTestAlert) -> None:
    async def alert_test(p: dict) -> dict:
        if "id" not in p:
            raise ValidationError("Falta 'id'")
        await test_alert(p["id"], p.get("kind"))
        return {"id": p["id"]}

    c.commands.register("alert.test", alert_test)
    project(
        c.bus, c.hub, AlertTriggered, "alert.play",
        lambda e: {"widget_id": e.widget_id, "alert_id": e.alert_id, "kind": e.kind, "user": e.user,
                   "amount": e.amount, "title": e.title, "text": e.text, "variables": e.variables},
    )

    async def variables_snapshot() -> list[dict]:
        return [{"key": v.key, "label": v.label, "sample": v.sample} for v in VARIABLES]

    c.snapshots.register("alert_variables", variables_snapshot, channels=("admin",))
