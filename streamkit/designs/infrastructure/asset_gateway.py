"""Adaptador hacia el contexto Assets: lee y guarda archivos subidos sin que Designs conozca su implementación."""
from __future__ import annotations

from streamkit.designs.domain.portable import UPLOADED_PREFIX


class StorageAssetGateway:
    def __init__(self, storage) -> None:        # `assets.storage` del contenedor (AssetStorage)
        self._storage = storage

    def read(self, url: str) -> bytes | None:
        if not url.startswith(UPLOADED_PREFIX):
            return None
        return self._storage.read(url[len(UPLOADED_PREFIX):])

    def store(self, filename: str, data: bytes) -> str:
        return self._storage.save(filename, data)["url"]
