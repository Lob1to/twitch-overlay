from __future__ import annotations

import logging

from streamkit.goals.application.manage_goals import AddGoalProgress, GoalQueries
from streamkit.goals.domain.metrics import metrics
from streamkit.stream_events.domain.events import StreamEventReceived

log = logging.getLogger("streamkit.goals")


class ApplyStreamEventToGoals:
    """Reacciona a cada evento del stream y suma a las metas cuya métrica lo reconozca."""

    def __init__(self, queries: GoalQueries, add_progress: AddGoalProgress) -> None:
        self._queries = queries
        self._add = add_progress

    async def __call__(self, received: StreamEventReceived) -> None:
        event = received.stream_event
        for goal in await self._queries.list():
            metric = metrics.get(goal.metric)
            if metric is None:
                continue
            try:
                amount = metric.extract(event)
                if amount:
                    log.info("meta '%s' +%s (%s de %s)", goal.name, amount, event.kind, event.user)
                    await self._add(goal.id, amount)
            except Exception:  # noqa: BLE001 - una meta con problemas no debe impedir actualizar las demás
                log.exception("no se pudo aplicar %s a la meta '%s'", event.kind, goal.name)
