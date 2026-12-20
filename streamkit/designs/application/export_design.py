from __future__ import annotations

import re

from streamkit.designs.application.ports import AssetGateway, BundleCodec
from streamkit.designs.application.queries import DesignQueries
from streamkit.designs.domain.portable import ASSET_PREFIX, UPLOADED_PREFIX, build_manifest, rewrite_assets

EXTENSION = ".alertdesign"
_UNSAFE = re.compile(r"[^\w .-]+", re.UNICODE)


class ExportDesign:
    """Empaqueta un diseño con las imágenes y sonidos subidos que usa, para llevarlo a otra instalación."""

    def __init__(self, queries: DesignQueries, assets: AssetGateway, codec: BundleCodec) -> None:
        self._queries = queries
        self._assets = assets
        self._codec = codec

    async def __call__(self, design_id: str) -> tuple[str, bytes]:
        design = await self._queries.get(design_id)
        files: dict[str, bytes] = {}

        def to_asset_ref(url: str) -> str:
            if not url.startswith(UPLOADED_PREFIX):
                return url                      # icono incluido o URL externa: viaja tal cual
            data = self._assets.read(url)
            if data is None:
                return ""                       # el archivo ya no existe: se exporta sin él
            name = url[len(UPLOADED_PREFIX):]
            files[f"assets/{name}"] = data
            return f"{ASSET_PREFIX}{name}"

        document = rewrite_assets(design.document(), to_asset_ref)
        manifest = build_manifest(design.name, document)
        stem = _UNSAFE.sub("", design.name).strip(" .") or "diseno"
        return f"{stem}{EXTENSION}", self._codec.pack(manifest, files)
