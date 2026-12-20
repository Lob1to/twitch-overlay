from __future__ import annotations

from streamkit.designs.application.create_design import CreateDesign
from streamkit.designs.application.ports import AssetGateway, BundleCodec
from streamkit.designs.domain.design import Design
from streamkit.designs.domain.portable import ASSET_PREFIX, read_manifest, rewrite_assets


class ImportDesign:
    """Crea un diseño NUEVO desde un archivo exportado; sus imágenes y sonidos se guardan en esta instalación."""

    def __init__(self, create: CreateDesign, assets: AssetGateway, codec: BundleCodec) -> None:
        self._create = create
        self._assets = assets
        self._codec = codec

    async def __call__(self, data: bytes) -> Design:
        manifest, files = self._codec.unpack(data)
        name, document = read_manifest(manifest)

        def from_asset_ref(ref: str) -> str:
            if not ref.startswith(ASSET_PREFIX):
                return ref
            entry = ref[len(ASSET_PREFIX):]
            content = files.get(f"assets/{entry}")
            return self._assets.store(entry, content) if content else ""

        return await self._create(name=name, document=rewrite_assets(document, from_asset_ref))
