"""HTTP del contexto Designs: descarga y subida de diseños (archivos, no JSON por WebSocket)."""
from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile

from streamkit.designs.application.export_design import ExportDesign
from streamkit.designs.application.import_design import ImportDesign
from streamkit.designs.presentation.serializers import design_to_dict
from streamkit.shared.domain.errors import DomainError, NotFound
from streamkit.shared.infrastructure.http_auth import admin_guard

MAX_IMPORT_BYTES = 48 * 1024 * 1024


def build_router(*, export: ExportDesign, import_: ImportDesign,
                 admin_token: str, allowed_hosts: frozenset[str] = frozenset()) -> APIRouter:
    router = APIRouter(prefix="/api/designs", dependencies=[Depends(admin_guard(admin_token, allowed_hosts))])

    @router.get("/{design_id}/export")
    async def export_design(design_id: str):
        try:
            filename, content = await export(design_id)
        except NotFound as exc:
            raise HTTPException(status_code=404, detail=exc.message) from exc
        headers = {"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"}
        return Response(content, media_type="application/octet-stream", headers=headers)

    @router.post("/import")
    async def import_design(file: UploadFile = File(...)):
        data = await file.read(MAX_IMPORT_BYTES + 1)
        if len(data) > MAX_IMPORT_BYTES:
            raise HTTPException(status_code=422, detail="El archivo es demasiado grande")
        try:
            return design_to_dict(await import_(data))
        except DomainError as exc:
            raise HTTPException(status_code=422, detail=exc.message) from exc

    return router
