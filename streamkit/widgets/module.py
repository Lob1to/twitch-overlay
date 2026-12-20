from __future__ import annotations

from streamkit.widgets.application.create_widget import CreateWidget
from streamkit.widgets.application.delete_widget import DeleteWidget
from streamkit.widgets.application.move_widget import MoveWidget
from streamkit.widgets.application.queries import WidgetQueries
from streamkit.widgets.application.update_widget import UpdateWidget
from streamkit.widgets.infrastructure.cached_repository import CachedWidgetRepository
from streamkit.widgets.infrastructure.django_repository import DjangoWidgetRepository
from streamkit.widgets.presentation import realtime
from streamkit.widgets.types import load_all


def setup(c) -> None:
    load_all()  # registra todos los tipos de widget del paquete `types`
    repo = CachedWidgetRepository(DjangoWidgetRepository())
    create = CreateWidget(repo, c.bus)
    update = UpdateWidget(repo, c.bus)
    move = MoveWidget(repo, c.bus)
    delete = DeleteWidget(repo, c.bus)
    queries = WidgetQueries(repo)

    c.provide("widgets.repo", repo)
    c.provide("widgets.queries", queries)
    c.provide("widgets.create", create)
    c.provide("widgets.update", update)
    realtime.register(c, create=create, update=update, move=move, delete=delete, queries=queries)


async def startup(c) -> None:
    await c.require("widgets.repo").load()
