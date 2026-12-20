"""Casos de uso de metas, uno por clase.

Todos los que MODIFICAN una meta comparten un mismo `asyncio.Lock` (lo crea goals/module.py): leer-modificar-guardar
no es atómico, y sin el candado un cheer que llega mientras se edita la meta a mano podría pisar el cambio.
"""
from __future__ import annotations

import asyncio
from typing import Any

from streamkit.goals.domain.events import GoalChanged, GoalCreated, GoalDeleted
from streamkit.goals.domain.goal import Goal
from streamkit.goals.domain.metrics import get_metric
from streamkit.goals.domain.repository import GoalRepository
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import NotFound


class GoalQueries:
    def __init__(self, repo: GoalRepository) -> None:
        self._repo = repo

    async def list(self) -> list[Goal]:
        return await self._repo.list()

    async def get(self, goal_id: str) -> Goal:
        goal = await self._repo.get(goal_id)
        if goal is None:
            raise NotFound(f"No existe la meta {goal_id}")
        return goal


class CreateGoal:
    def __init__(self, repo: GoalRepository, bus: EventBus) -> None:
        self._repo, self._bus = repo, bus

    async def __call__(self, name: str, metric: str, target: int, current: int = 0) -> Goal:
        get_metric(metric)  # valida que exista
        goal = Goal.create(name, metric, target, current)
        await self._repo.save(goal)
        await self._bus.publish(GoalCreated(goal=goal.snapshot()))
        return goal


class UpdateGoal:
    def __init__(self, repo: GoalRepository, bus: EventBus, lock: asyncio.Lock | None = None) -> None:
        self._repo, self._bus = repo, bus
        self._lock = lock or asyncio.Lock()

    async def __call__(self, goal_id: str, patch: dict[str, Any]) -> Goal:
        async with self._lock:
            goal = await self._repo.get(goal_id)
            if goal is None:
                raise NotFound(f"No existe la meta {goal_id}")
            if "name" in patch:
                goal.rename(patch["name"])
            if "metric" in patch:
                get_metric(patch["metric"])
                goal.metric = patch["metric"]
            if "target" in patch:
                goal.set_target(patch["target"])
            if "current" in patch:
                goal.set_current(patch["current"])
            await self._repo.save(goal)
        await self._bus.publish(GoalChanged(goal=goal.snapshot()))
        return goal


class DeleteGoal:
    def __init__(self, repo: GoalRepository, bus: EventBus) -> None:
        self._repo, self._bus = repo, bus

    async def __call__(self, goal_id: str) -> None:
        if await self._repo.get(goal_id) is None:
            raise NotFound(f"No existe la meta {goal_id}")
        await self._repo.delete(goal_id)
        await self._bus.publish(GoalDeleted(goal_id=goal_id))


class ResetGoal:
    def __init__(self, repo: GoalRepository, bus: EventBus, lock: asyncio.Lock | None = None) -> None:
        self._repo, self._bus = repo, bus
        self._lock = lock or asyncio.Lock()

    async def __call__(self, goal_id: str) -> Goal:
        async with self._lock:
            goal = await self._repo.get(goal_id)
            if goal is None:
                raise NotFound(f"No existe la meta {goal_id}")
            goal.reset()
            await self._repo.save(goal)
        await self._bus.publish(GoalChanged(goal=goal.snapshot()))
        return goal


class AddGoalProgress:
    """Suma (o resta) progreso a una meta concreta. También lo usa el ajuste manual del admin."""

    def __init__(self, repo: GoalRepository, bus: EventBus, lock: asyncio.Lock | None = None) -> None:
        self._repo, self._bus = repo, bus
        self._lock = lock or asyncio.Lock()

    async def __call__(self, goal_id: str, amount: int) -> Goal:
        async with self._lock:
            goal = await self._repo.get(goal_id)
            if goal is None:
                raise NotFound(f"No existe la meta {goal_id}")
            goal.add(amount)
            await self._repo.save(goal)
        await self._bus.publish(GoalChanged(goal=goal.snapshot()))
        return goal
