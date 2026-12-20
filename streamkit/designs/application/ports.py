"""Lo que el contexto necesita del exterior (archivos subidos y empaquetado). Lo implementa `infrastructure/`."""
from __future__ import annotations

from typing import Protocol


class AssetGateway(Protocol):
    def read(self, url: str) -> bytes | None:
        """Contenido de un archivo subido (`/media/x.png`), o None si ya no existe."""

    def store(self, filename: str, data: bytes) -> str:
        """Guarda un archivo y devuelve su URL. Lanza ValidationError si el formato no está permitido."""


class BundleCodec(Protocol):
    def pack(self, manifest: dict, files: dict[str, bytes]) -> bytes: ...

    def unpack(self, data: bytes) -> tuple[dict, dict[str, bytes]]:
        """Lanza ValidationError si el archivo está dañado o es demasiado grande."""
