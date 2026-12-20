from __future__ import annotations

from streamkit.designs.application.create_design import CreateDesign
from streamkit.designs.application.delete_design import DeleteDesign
from streamkit.designs.application.duplicate_design import DuplicateDesign
from streamkit.designs.application.export_design import ExportDesign
from streamkit.designs.application.import_design import ImportDesign
from streamkit.designs.application.queries import DesignQueries
from streamkit.designs.application.update_design import UpdateDesign
from streamkit.designs.infrastructure.asset_gateway import StorageAssetGateway
from streamkit.designs.infrastructure.django_repository import DjangoDesignRepository
from streamkit.designs.infrastructure.zip_bundle import ZipBundleCodec
from streamkit.designs.layers import load_all as load_layers
from streamkit.designs.presentation import realtime
from streamkit.designs.presentation.router import build_router
from streamkit.designs.templates import load_all as load_templates


def setup(c) -> None:
    load_layers()      # registra todos los tipos de capa del paquete `layers`
    load_templates()   # y todas las plantillas del paquete `templates`

    repo = DjangoDesignRepository()
    queries = DesignQueries(repo)
    create = CreateDesign(repo, c.bus)
    update = UpdateDesign(repo, c.bus)
    delete = DeleteDesign(repo, c.bus)
    duplicate = DuplicateDesign(queries, create)

    assets = StorageAssetGateway(c.require("assets.storage"))
    codec = ZipBundleCodec()
    export = ExportDesign(queries, assets, codec)
    import_ = ImportDesign(create, assets, codec)

    c.provide("designs.queries", queries)
    realtime.register(c, create=create, update=update, delete=delete, duplicate=duplicate, queries=queries)
    s = c.settings
    c.routers.append(build_router(export=export, import_=import_, admin_token=s.admin_token,
                                  allowed_hosts=s.allowed_hosts))
