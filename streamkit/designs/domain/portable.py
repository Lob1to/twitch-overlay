"""Formato portable de un diseño (lo que se exporta/importa). Reglas puras, sin archivos ni zip.

Un diseño exportado es un manifiesto JSON `{format, version, name, document}`. Las imágenes y sonidos SUBIDOS
(`/media/...`) no viajan como URL (no existirían en otra instalación): se sustituyen por `asset:<archivo>` y el
archivo se empaqueta aparte. Los iconos incluidos (`/static/...`) y las URL externas se dejan tal cual.
"""
from __future__ import annotations

import copy
from typing import Any, Callable

from streamkit.designs.domain.design import SETTINGS_FIELDS
from streamkit.designs.domain.layer_type import ASSET_KINDS, layer_types
from streamkit.shared.domain.errors import ValidationError

FORMAT = "overlay-studio.alert-design"
VERSION = 1
UPLOADED_PREFIX = "/media/"
ASSET_PREFIX = "asset:"


def rewrite_assets(document: dict[str, Any], rewrite: Callable[[str], str]) -> dict[str, Any]:
    """Copia del documento donde cada URL de archivo (sonido del diseño, `src` de imágenes...) pasa por `rewrite`."""
    out = copy.deepcopy(document)
    for spec in SETTINGS_FIELDS:
        if spec.kind in ASSET_KINDS and isinstance(out.get(spec.key), str) and out[spec.key]:
            out[spec.key] = rewrite(out[spec.key])
    layers = out.get("layers", [])
    if not isinstance(layers, list) or not all(isinstance(layer, dict) for layer in layers):
        raise ValidationError("'layers' no es válido")
    for layer in layers:
        for key in layer_types.get(layer.get("type")).asset_keys():
            if isinstance(layer.get(key), str) and layer[key]:
                layer[key] = rewrite(layer[key])
    return out


def build_manifest(name: str, document: dict[str, Any]) -> dict[str, Any]:
    return {"format": FORMAT, "version": VERSION, "name": name, "document": document}


def read_manifest(data: Any) -> tuple[str, dict[str, Any]]:
    """Valida el manifiesto y devuelve (nombre, documento). El documento aún debe normalizarlo `Design`."""
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValidationError("Este archivo no es un diseño de alerta de Overlay Studio")
    version = data.get("version")
    if not isinstance(version, int) or version > VERSION:
        raise ValidationError("Este diseño es de una versión más nueva de Overlay Studio; actualiza la aplicación")
    document = data.get("document")
    if not isinstance(document, dict):
        raise ValidationError("El diseño no tiene contenido")
    return str(data.get("name") or "Diseño importado"), document
