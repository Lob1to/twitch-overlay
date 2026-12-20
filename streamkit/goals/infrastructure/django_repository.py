from __future__ import annotations

from asgiref.sync import sync_to_async

from streamkit.goals.domain.goal import Goal
from streamkit.goals.infrastructure.django_app.models import GoalRecord


def _to_domain(r: GoalRecord) -> Goal:
    return Goal(id=r.id, name=r.name, metric=r.metric, current=r.current, target=r.target)


class DjangoGoalRepository:
    @sync_to_async
    def list(self) -> list[Goal]:
        return [_to_domain(r) for r in GoalRecord.objects.all()]

    @sync_to_async
    def get(self, goal_id: str) -> Goal | None:
        r = GoalRecord.objects.filter(pk=goal_id).first()
        return _to_domain(r) if r else None

    @sync_to_async
    def save(self, goal: Goal) -> None:
        GoalRecord.objects.update_or_create(
            id=goal.id,
            defaults=dict(name=goal.name, metric=goal.metric, current=goal.current, target=goal.target),
        )

    @sync_to_async
    def delete(self, goal_id: str) -> None:
        GoalRecord.objects.filter(pk=goal_id).delete()
