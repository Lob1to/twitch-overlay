"""Lista los módulos JS de una carpeta para que el frontend los cargue solo (sin tocar un index)."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException

ALLOWED_FOLDERS = {"widgets", "admin/fields", "admin/panels", "design/layers"}


def build_router(static_dir: Path) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/ui-modules/{folder:path}")
    async def list_modules(folder: str) -> list[str]:
        if folder not in ALLOWED_FOLDERS:
            raise HTTPException(status_code=404)
        base = static_dir / "js" / folder
        files = sorted(p.name for p in base.glob("*.js") if not p.name.startswith("_"))
        return [f"/static/js/{folder}/{name}" for name in files]

    return router
