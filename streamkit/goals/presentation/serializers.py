from __future__ import annotations

from typing import Any

from streamkit.goals.domain.goal import Goal
from streamkit.goals.domain.metrics import Metric


def goal_to_dict(g: Goal) -> dict[str, Any]:
    return {"id": g.id, "name": g.name, "metric": g.metric, "current": g.current,
            "target": g.target, "percent": g.percent}


def metric_to_dict(m: Metric) -> dict[str, str]:
    return {"key": m.key, "label": m.label, "unit": m.unit}
