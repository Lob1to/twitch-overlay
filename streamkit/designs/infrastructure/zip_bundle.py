"""Empaquetado de un diseño exportado: un .zip con `design.json` y `assets/<archivo>`.

Al leer se desconfía de todo: tamaños declarados que mienten, demasiados archivos, nombres raros.
Nunca se extrae a disco; solo se leen en memoria las entradas `design.json` y `assets/<nombre>`.
También se acepta un `.json` suelto (diseño sin archivos, útil para editarlo a mano).
"""
from __future__ import annotations

import io
import json
import zipfile

from streamkit.shared.domain.errors import ValidationError

MANIFEST = "design.json"
ASSETS_DIR = "assets/"
MAX_ENTRIES = 60
MAX_FILE_BYTES = 8 * 1024 * 1024          # igual que una subida normal
MAX_TOTAL_BYTES = 40 * 1024 * 1024
MAX_MANIFEST_BYTES = 2 * 1024 * 1024


def _read_limited(fh, limit: int, what: str) -> bytes:
    data = fh.read(limit + 1)             # no fiarse de `file_size`: se lee de verdad y se corta
    if len(data) > limit:
        raise ValidationError(f"{what} es demasiado grande")
    return data


class ZipBundleCodec:
    def pack(self, manifest: dict, files: dict[str, bytes]) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2))
            for name, data in files.items():
                zf.writestr(name, data)
        return buffer.getvalue()

    def unpack(self, data: bytes) -> tuple[dict, dict[str, bytes]]:
        if data[:2] != b"PK":
            return self._unpack_json(data), {}
        try:
            zf = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            raise ValidationError("El archivo está dañado: no es un .zip válido") from None
        with zf:
            entries = zf.infolist()
            if len(entries) > MAX_ENTRIES:
                raise ValidationError("El archivo contiene demasiados elementos")
            if MANIFEST not in zf.namelist():
                raise ValidationError(f"Falta '{MANIFEST}' dentro del archivo")
            with zf.open(MANIFEST) as fh:
                manifest = self._load_json(_read_limited(fh, MAX_MANIFEST_BYTES, "El diseño"))
            files: dict[str, bytes] = {}
            total = 0
            for info in entries:
                name = info.filename
                flat = name[len(ASSETS_DIR):]
                if info.is_dir() or not name.startswith(ASSETS_DIR) or not flat or "/" in flat or "\\" in flat:
                    continue                  # solo `assets/<archivo>` plano; el resto se ignora
                with zf.open(info) as fh:
                    content = _read_limited(fh, MAX_FILE_BYTES, f"'{flat}'")
                total += len(content)
                if total > MAX_TOTAL_BYTES:
                    raise ValidationError("Los archivos del paquete superan el tamaño permitido")
                files[name] = content
        return manifest, files

    def _unpack_json(self, data: bytes) -> dict:
        if len(data) > MAX_MANIFEST_BYTES:
            raise ValidationError("El diseño es demasiado grande")
        return self._load_json(data)

    @staticmethod
    def _load_json(raw: bytes) -> dict:
        try:
            return json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            raise ValidationError("El archivo no tiene un formato válido") from None
