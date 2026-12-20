"""Biblioteca de recursos: iconos incluidos + archivos que sube el streamer."""
from __future__ import annotations

import re
import secrets
from pathlib import Path

from streamkit.shared.domain.errors import NotFound, ValidationError

ALLOWED = {
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image", ".webp": "image", ".svg": "image",
    ".mp3": "audio", ".ogg": "audio", ".wav": "audio",
}
MAX_BYTES = 8 * 1024 * 1024
_SAFE = re.compile(r"[^a-zA-Z0-9._-]+")


class AssetStorage:
    def __init__(self, uploads_dir: Path, builtin_dir: Path) -> None:
        self.uploads_dir = uploads_dir
        self.builtin_dir = builtin_dir
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, data: bytes) -> dict:
        ext = Path(filename or "").suffix.lower()
        if ext not in ALLOWED:
            raise ValidationError(f"Formato no permitido ({ext or 'sin extensión'}). Usa: {', '.join(sorted(ALLOWED))}")
        if not data:
            raise ValidationError("El archivo está vacío")
        if len(data) > MAX_BYTES:
            raise ValidationError("El archivo supera los 8 MB")
        stem = _SAFE.sub("-", Path(filename).stem).strip("-.")[:40] or "archivo"
        name = f"{stem}-{secrets.token_hex(3)}{ext}"
        (self.uploads_dir / name).write_bytes(data)
        return self._item(name, "/media", ALLOWED[ext])

    def read(self, name: str) -> bytes | None:
        """Contenido de un archivo subido, o None si no existe."""
        path = self.uploads_dir / Path(name).name
        return path.read_bytes() if path.is_file() else None

    def delete(self, name: str) -> None:
        path = self.uploads_dir / Path(name).name   # .name evita rutas con ../
        if not path.is_file():
            raise NotFound("Archivo no encontrado")
        path.unlink()

    def list(self) -> dict[str, list[dict]]:
        return {
            "builtin": self._scan(self.builtin_dir, "/static/icons"),
            "uploads": self._scan(self.uploads_dir, "/media"),
        }

    def _scan(self, folder: Path, prefix: str) -> list[dict]:
        if not folder.is_dir():
            return []
        files = sorted((p for p in folder.iterdir() if p.suffix.lower() in ALLOWED), key=lambda p: p.name)
        return [self._item(p.name, prefix, ALLOWED[p.suffix.lower()]) for p in files]

    @staticmethod
    def _item(name: str, prefix: str, kind: str) -> dict:
        return {"name": name, "url": f"{prefix}/{name}", "kind": kind}
