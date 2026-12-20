from __future__ import annotations

from streamkit.goals.application.manage_goals import (
    AddGoalProgress, CreateGoal, DeleteGoal, GoalQueries, ResetGoal, UpdateGoal,
)
from streamkit.goals.domain.events import GoalChanged, GoalCreated, GoalDeleted
from streamkit.goals.domain.metrics import metrics
from streamkit.goals.presentation.serializers import goal_to_dict, metric_to_dict
from streamkit.realtime.projection import project
from streamkit.shared.domain.errors import ValidationError


def _require(payload: dict, key: str):
    if key not in payload:
        raise ValidationError(f"Falta '{key}'")
    return payload[key]


def register(c, *, create: CreateGoal, update: UpdateGoal, delete: DeleteGoal,
             reset: ResetGoal, add: AddGoalProgress, queries: GoalQueries) -> None:
    async def goal_create(p: dict) -> dict:
        g = await create(p.get("name", "Nueva meta"), _require(p, "metric"), p.get("target", 100), p.get("current", 0))
        return goal_to_dict(g)

    async def goal_update(p: dict) -> dict:
        return goal_to_dict(await update(_require(p, "id"), {k: v for k, v in p.items() if k != "id"}))

    async def goal_delete(p: dict) -> dict:
        await delete(_require(p, "id"))
        return {"id": p["id"]}

    async def goal_reset(p: dict) -> dict:
        return goal_to_dict(await reset(_require(p, "id")))

    async def goal_add(p: dict) -> dict:
        return goal_to_dict(await add(_require(p, "id"), _require(p, "amount")))

    c.commands.register("goal.create", goal_create)
    c.commands.register("goal.update", goal_update)
    c.commands.register("goal.delete", goal_delete)
    c.commands.register("goal.reset", goal_reset)
    c.commands.register("goal.add", goal_add)

    project(c.bus, c.hub, GoalCreated, "goal.created", lambda e: goal_to_dict(e.goal))
    project(c.bus, c.hub, GoalChanged, "goal.updated", lambda e: goal_to_dict(e.goal))
    project(c.bus, c.hub, GoalDeleted, "goal.deleted", lambda e: {"id": e.goal_id})

    async def goals_snapshot() -> list[dict]:
        return [goal_to_dict(g) for g in await queries.list()]

    async def metrics_snapshot() -> list[dict]:
        return [metric_to_dict(m) for m in metrics.values()]

    c.snapshots.register("goals", goals_snapshot)
    c.snapshots.register("metrics", metrics_snapshot)
