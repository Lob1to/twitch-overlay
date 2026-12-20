from __future__ import annotations

from streamkit.goals.domain.goal import Goal


class InMemoryGoalRepository:
    def __init__(self) -> None:
        self._items: dict[str, Goal] = {}

    async def list(self) -> list[Goal]:
        return [g.snapshot() for g in self._items.values()]

    async def get(self, goal_id: str) -> Goal | None:
        g = self._items.get(goal_id)
        return g.snapshot() if g else None

    async def save(self, goal: Goal) -> None:
        self._items[goal.id] = goal.snapshot()

    async def delete(self, goal_id: str) -> None:
        self._items.pop(goal_id, None)
