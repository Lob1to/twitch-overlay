"""Protección contra páginas de otros sitios (CSRF y secuestro de WebSocket).

Un navegador deja que CUALQUIER página abra `ws://localhost:8000/...` o envíe un formulario a
`http://localhost:8000/...`. Si el panel no tiene `ADMIN_TOKEN`, eso permitiría que un sitio ajeno,
abierto en otra pestaña, controle tu overlay. Los navegadores siempre informan la cabecera `Origin`,
así que basta con exigir que coincida con el servidor.

- Sin cabecera `Origin` (curl, scripts, tests): se permite; no es una página de otro sitio.
- `Origin` igual al `Host` de la petición, o a algún host de `BASE_URL` / `ALLOWED_ORIGINS`: se permite.
- Cualquier otro caso: se rechaza.
"""
from __future__ import annotations

from urllib.parse import urlsplit


def host_of(value: str) -> str:
    """'http://Ejemplo.com:8000/x' o 'ejemplo.com:8000' -> 'ejemplo.com:8000'."""
    value = (value or "").strip().lower()
    if not value:
        return ""
    return urlsplit(value if "//" in value else f"//{value}").netloc


def origin_allowed(origin: str | None, host: str | None, allowed_hosts: frozenset[str] = frozenset()) -> bool:
    if not origin:
        return True
    netloc = host_of(origin) if origin.lower() != "null" else ""
    if not netloc:
        return False
    return netloc == (host or "").strip().lower() or netloc in allowed_hosts
