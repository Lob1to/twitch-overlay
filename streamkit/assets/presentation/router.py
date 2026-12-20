from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi import HTTPException

from streamkit.assets.application.storage import MAX_BYTES, AssetStorage
from streamkit.shared.domain.errors import DomainError
from streamkit.shared.infrastructure.http_auth import admin_guard


def build_router(storage: AssetStorage, admin_token: str, allowed_hosts: frozenset[str] = frozenset()) -> APIRouter:
    router = APIRouter(prefix="/api", dependencies=[Depends(admin_guard(admin_token, allowed_hosts))])

    @router.get("/assets")
    async def list_assets():
        return storage.list()

    @router.post("/uploads")
    async def upload(file: UploadFile = File(...)):
        data = await file.read(MAX_BYTES + 1)
        try:
            return storage.save(file.filename or "", data)
        except DomainError as exc:
            raise HTTPException(status_code=422, detail=exc.message) from exc

    @router.delete("/uploads/{name}")
    async def remove(name: str):
        try:
            storage.delete(name)
        except DomainError as exc:
            raise HTTPException(status_code=404, detail=exc.message) from exc
        return {"ok": True}

    return router
