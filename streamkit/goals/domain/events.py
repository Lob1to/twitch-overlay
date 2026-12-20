from dataclasses import dataclass

from streamkit.goals.domain.goal import Goal
from streamkit.shared.domain.events import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GoalCreated(DomainEvent):
    goal: Goal


@dataclass(frozen=True, kw_only=True)
class GoalChanged(DomainEvent):
    goal: Goal


@dataclass(frozen=True, kw_only=True)
class GoalDeleted(DomainEvent):
    goal_id: str
