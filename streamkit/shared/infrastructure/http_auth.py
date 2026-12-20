"""Autenticación HTTP del panel admin (token opcional + comprobación de origen), reutilizable por cualquier router."""
from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, Query, Request

from streamkit.shared.infrastructure.origin import origin_allowed


def admin_guard(admin_token: str, allowed_hosts: frozenset[str] = frozenset()):
    """Devuelve una dependencia de FastAPI.

    1. Rechaza peticiones que vienen de una página de otro sitio (cabecera `Origin` ajena).
    2. Si hay `ADMIN_TOKEN`, lo exige por cabecera `X-Admin-Token` o `?token=`.
    """

    def _guard(request: Request, x_admin_token: str | None = Header(None), token: str | None = Query(None)) -> None:
        if not origin_allowed(request.headers.get("origin"), request.headers.get("host"), allowed_hosts):
            raise HTTPException(status_code=403, detail="Origen no permitido")
        given = x_admin_token or token or ""
        if admin_token and not secrets.compare_digest(admin_token, given):
            raise HTTPException(status_code=401, detail="Token de admin inválido")

    return _guard
