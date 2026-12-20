"""Diseños: reglas puras (capas, documento, formato portable, paquete zip) sin servidor."""
import io
import json
import zipfile

import pytest

from streamkit.designs.application.create_design import CreateDesign
from streamkit.designs.application.export_design import ExportDesign
from streamkit.designs.application.import_design import ImportDesign
from streamkit.designs.application.queries import DesignQueries
from streamkit.designs.domain.design import MAX_LAYERS, Design
from streamkit.designs.domain.layer_type import layer_types
from streamkit.designs.domain.portable import FORMAT, build_manifest, read_manifest, rewrite_assets
from streamkit.designs.domain.template import design_templates
from streamkit.designs.infrastructure.memory_repository import InMemoryDesignRepository
from streamkit.designs.infrastructure.zip_bundle import ZipBundleCodec
from streamkit.designs.layers import load_all as load_layers
from streamkit.designs.templates import load_all as load_templates
from streamkit.shared.application.event_bus import EventBus
from streamkit.shared.domain.errors import ValidationError

load_layers()
load_templates()


# ---------------------------------------------------------------- capas
def test_layer_gets_defaults_and_drops_unknown_keys():
    layer = layer_types.get("rect").normalize({"type": "rect", "x": 10, "hack": "<script>"})
    assert layer["x"] == 10 and layer["width"] == 260 and layer["radius"] == 16
    assert "hack" not in layer and layer["type"] == "rect" and len(layer["id"]) >= 8


def test_layer_values_are_clamped_and_validated():
    rect = layer_types.get("rect")
    assert rect.normalize({"opacity": 9, "width": -5, "rotation": 999})["opacity"] == 1
    assert rect.normalize({"width": -5})["width"] == 1
    assert rect.normalize({"rotation": 999})["rotation"] == 360
    with pytest.raises(ValidationError):
        rect.normalize({"fill": "url(javascript:alert(1))"})
    with pytest.raises(ValidationError):
        layer_types.get("image").normalize({"src": "javascript:alert(1)"})
    with pytest.raises(ValidationError):
        layer_types.get("text").normalize({"font": "comic-sans"})


def test_unknown_layer_type_is_rejected():
    with pytest.raises(ValidationError):
        layer_types.get("video")
    with pytest.raises(ValidationError):
        Design.create("x", {"layers": [{"type": "video"}]})


def test_every_layer_type_describes_its_fields_for_the_editor():
    for t in layer_types.all():
        data = t.to_dict()
        keys = [f["key"] for f in data["fields"]]
        assert len(keys) == len(set(keys)) and {"x", "y", "width", "height", "opacity"} <= set(keys)
        for f in data["fields"]:   # toda condición `when` apunta a un campo que existe
            assert f["when"] is None or f["when"]["key"] in keys


# ---------------------------------------------------------------- documento
def test_design_settings_are_clamped_and_layers_replaced():
    d = Design.create("  Mi alerta  ", {"width": 99999, "duration_ms": 1, "volume": 3, "animation": "pop"})
    assert (d.name, d.width, d.duration_ms, d.volume, d.animation) == ("Mi alerta", 1920, 1000, 1, "pop")
    d.apply({"layers": [{"type": "text"}, {"type": "rect"}]})
    assert [layer["type"] for layer in d.layers] == ["text", "rect"]
    d.apply({"width": 800})
    assert len(d.layers) == 2                     # un cambio sin `layers` no toca las capas
    with pytest.raises(ValidationError):
        d.apply({"animation": "explotar"})
    with pytest.raises(ValidationError):
        d.apply({"name": "   "})


def test_duplicate_layer_ids_are_fixed_and_limit_enforced():
    d = Design.create("x", {"layers": [{"type": "rect", "id": "a"}, {"type": "rect", "id": "a"}]})
    assert len({layer["id"] for layer in d.layers}) == 2
    with pytest.raises(ValidationError):
        d.apply({"layers": [{"type": "rect"}] * (MAX_LAYERS + 1)})
    with pytest.raises(ValidationError):
        d.apply({"layers": "no es una lista"})


def test_failed_update_leaves_nothing_half_applied():
    d = Design.create("x", {"layers": [{"type": "rect"}]})
    draft = d.snapshot()
    with pytest.raises(ValidationError):
        draft.apply({"name": "nuevo", "layers": [{"type": "nope"}]})
    assert d.name == "x" and len(d.layers) == 1   # el original no cambia: la aplicación trabaja sobre una copia


def test_every_template_is_valid_and_uses_known_variables():
    assert {t.key for t in design_templates.all()} >= {"classic", "banner", "character", "minimal"}
    for template in design_templates.all():
        doc = template.document()
        design = Design.create(template.label, doc)
        assert design.layers and design.document()["layers"] == doc["layers"]   # normalizar dos veces no cambia nada


# ---------------------------------------------------------------- formato portable
def test_rewrite_assets_touches_only_file_fields():
    doc = Design.create("x", {"sound": "/media/s.mp3", "layers": [
        {"type": "image", "src": "/media/a.png"}, {"type": "text", "text": "/media/no-es-archivo"}]}).document()
    out = rewrite_assets(doc, lambda url: f"[{url}]")
    assert out["sound"] == "[/media/s.mp3]" and out["layers"][0]["src"] == "[/media/a.png]"
    assert out["layers"][1]["text"] == "/media/no-es-archivo"
    assert doc["sound"] == "/media/s.mp3"         # no muta el original


@pytest.mark.parametrize("bad", [None, [], {}, {"format": "otra-cosa"}, {"format": FORMAT, "version": 99, "document": {}},
                                 {"format": FORMAT, "version": 1, "document": "x"}])
def test_manifest_rejects_foreign_or_newer_files(bad):
    with pytest.raises(ValidationError):
        read_manifest(bad)


# ---------------------------------------------------------------- zip
def make_zip(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_zip_roundtrip_and_plain_json():
    codec = ZipBundleCodec()
    manifest = build_manifest("Hola", {"layers": []})
    packed = codec.pack(manifest, {"assets/a.png": b"123"})
    assert codec.unpack(packed) == (manifest, {"assets/a.png": b"123"})
    assert codec.unpack(json.dumps(manifest).encode()) == (manifest, {})


def test_zip_ignores_dangerous_names_and_rejects_abuse():
    codec = ZipBundleCodec()
    ok = json.dumps(build_manifest("x", {})).encode()
    sneaky = make_zip({"design.json": ok, "assets/../../evil.png": b"x", "assets/sub/dir.png": b"x",
                       "/etc/passwd": b"x", "assets/fine.png": b"ok"})
    _, files = codec.unpack(sneaky)
    assert list(files) == ["assets/fine.png"]     # solo archivos planos dentro de assets/
    for bad in (b"esto no es nada", make_zip({"otro.json": ok}), make_zip({"design.json": b"{rota"}),
                make_zip({"design.json": ok, **{f"assets/{i}.png": b"x" for i in range(200)}}),
                make_zip({"design.json": ok, "assets/big.png": b"0" * (9 * 1024 * 1024)})):
        with pytest.raises(ValidationError):
            codec.unpack(bad)


# ---------------------------------------------------------------- exportar / importar (casos de uso)
class FakeAssets:
    def __init__(self):
        self.files = {"/media/hero.png": b"PNGDATA", "/media/ding.mp3": b"MP3DATA"}
        self.stored: dict[str, bytes] = {}

    def read(self, url):
        return self.files.get(url)

    def store(self, filename, data):
        url = f"/media/new-{filename}"
        self.stored[url] = data
        return url


async def test_export_then_import_moves_the_assets_along():
    repo, bus, assets, codec = InMemoryDesignRepository(), EventBus(), FakeAssets(), ZipBundleCodec()
    create = CreateDesign(repo, bus)
    original = await create(name="Dragón", document={"sound": "/media/ding.mp3", "layers": [
        {"type": "image", "src": "/media/hero.png"}, {"type": "image", "src": "/static/icons/star.svg"},
        {"type": "image", "src": "https://example.com/x.png"}, {"type": "image", "src": "/media/borrada.png"}]})

    filename, blob = await ExportDesign(DesignQueries(repo), assets, codec)(original.id)
    assert filename == "Dragón.alertdesign"
    manifest, files = codec.unpack(blob)
    assert set(files) == {"assets/hero.png", "assets/ding.mp3"}          # solo viaja lo subido y existente
    assert manifest["document"]["layers"][0]["src"] == "asset:hero.png"
    assert manifest["document"]["layers"][1]["src"] == "/static/icons/star.svg"
    assert manifest["document"]["layers"][3]["src"] == ""                # archivo perdido: se exporta sin él

    imported = await ImportDesign(create, assets, codec)(blob)
    assert imported.id != original.id and imported.name == "Dragón"
    assert imported.sound == "/media/new-ding.mp3"
    assert imported.layers[0]["src"] == "/media/new-hero.png"
    assert assets.stored == {"/media/new-hero.png": b"PNGDATA", "/media/new-ding.mp3": b"MP3DATA"}
    assert imported.layers[1]["src"] == "/static/icons/star.svg" and imported.layers[2]["src"] == "https://example.com/x.png"
