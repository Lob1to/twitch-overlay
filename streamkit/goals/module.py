from __future__ import annotations

import asyncio

from streamkit.goals.application.apply_stream_event import ApplyStreamEventToGoals
from streamkit.goals.application.manage_goals import (
    AddGoalProgress, CreateGoal, DeleteGoal, GoalQueries, ResetGoal, UpdateGoal,
)
from streamkit.goals.domain.metrics import load_all
from streamkit.goals.infrastructure.django_repository import DjangoGoalRepository
from streamkit.goals.presentation import realtime
from streamkit.stream_events.domain.events import StreamEventReceived


def setup(c) -> None:
    load_all()  # registra todas las métricas del paquete `metrics`
    repo = DjangoGoalRepository()
    queries = GoalQueries(repo)
    lock = asyncio.Lock()   # una sola escritura de metas a la vez (ver manage_goals.py)
    create, update = CreateGoal(repo, c.bus), UpdateGoal(repo, c.bus, lock)
    delete, reset = DeleteGoal(repo, c.bus), ResetGoal(repo, c.bus, lock)
    add = AddGoalProgress(repo, c.bus, lock)

    c.provide("goals.queries", queries)
    c.provide("goals.create", create)
    realtime.register(c, create=create, update=update, delete=delete, reset=reset, add=add, queries=queries)

    c.bus.subscribe(StreamEventReceived, ApplyStreamEventToGoals(queries, add))
