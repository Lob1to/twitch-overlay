"""Diseños contra la app real: comandos por WebSocket, alertas que los usan y exportar/importar por HTTP."""
import pytest

from .helpers import Session
from .test_security import PNG, secured, upload  # noqa: F401  (secured es un fixture)


@pytest.fixture
def studio(client):
    with client.websocket_connect("/ws/admin") as a, client.websocket_connect("/ws/overlay") as o:
        yield client, Session(a), Session(o)


def make_design(admin, **document):
    return admin.call("design.create", {"name": "Prueba", **document})


# ---------------------------------------------------------------- estado inicial
def test_snapshot_gives_the_editor_what_it_needs_and_the_overlay_only_designs(studio):
    _, admin, overlay = studio
    snap = admin.snapshot
    assert {t["key"] for t in snap["layer_types"]["types"]} == {"rect", "ellipse", "text", "image"}
    assert {f["key"] for f in snap["layer_types"]["settings"]} >= {"width", "height", "sound", "volume", "animation"}
    assert {t["key"] for t in snap["design_templates"]} >= {"classic", "banner", "character", "minimal"}
    assert {v["key"] for v in snap["alert_variables"]} >= {"user", "amount", "message", "kind_label"}
    assert "designs" in overlay.snapshot                                   # OBS necesita los diseños para dibujarlos
    assert "layer_types" not in overlay.snapshot and "design_templates" not in overlay.snapshot


# ---------------------------------------------------------------- CRUD
def test_create_update_duplicate_delete_reach_both_screens(studio):
    _, admin, overlay = studio
    created = make_design(admin, template="banner", name="Mi banner")
    assert created["name"] == "Mi banner" and created["width"] == 720 and len(created["layers"]) == 5
    assert overlay.wait("design.created", lambda d: d["id"] == created["id"])["name"] == "Mi banner"

    layers = created["layers"] + [{"type": "text", "text": "{user} dice {message}", "x": 5}]
    updated = admin.call("design.update", {"id": created["id"], "layers": layers, "volume": 0.2, "sound": "/static/s.mp3"})
    assert len(updated["layers"]) == 6 and updated["layers"][-1]["text"] == "{user} dice {message}"
    live = overlay.wait("design.updated", lambda d: d["id"] == created["id"])      # OBS ve la edición en vivo
    assert live["volume"] == 0.2 and live["layers"][-1]["x"] == 5

    copy = admin.call("design.duplicate", {"id": created["id"]})
    assert copy["id"] != created["id"] and copy["name"] == "Mi banner (copia)" and len(copy["layers"]) == 6

    assert admin.call("design.delete", {"id": copy["id"]}) == {"id": copy["id"]}
    assert overlay.wait("design.deleted", lambda d: d["id"] == copy["id"])


def test_invalid_updates_are_rejected_without_side_effects(studio):
    _, admin, overlay = studio
    design = make_design(admin, layers=[{"type": "rect"}])
    for bad in ({"layers": [{"type": "magia"}]}, {"name": "  "}, {"animation": "volar"}, {"layers": [{"type": "rect", "fill": "x"}]}):
        assert admin.call("design.update", {"id": design["id"], **bad})["error"]["code"] == "validation_error"
    assert admin.call("design.update", {"id": "no-existe", "name": "x"})["error"]["code"] == "not_found"
    assert admin.call("design.create", {"template": "no-existe"})["error"]["code"] == "validation_error"
    assert admin.call("design.delete", {"id": "no-existe"})["error"]["code"] == "not_found"
    still = admin.call("design.update", {"id": design["id"], "name": "sigue igual"})
    assert len(still["layers"]) == 1


def test_designs_persist_in_the_database(studio):
    client, admin, _ = studio
    design = make_design(admin, layers=[{"type": "text", "text": "hola {user}"}], duration_ms=7000)
    with client.websocket_connect("/ws/overlay") as fresh:      # una conexión nueva recibe lo guardado
        saved = {d["id"]: d for d in fresh.receive_json()["payload"]["designs"]}[design["id"]]
    assert saved["duration_ms"] == 7000 and saved["layers"][0]["text"] == "hola {user}"


# ---------------------------------------------------------------- alertas con diseño
def make_alert(admin, **config):
    base = {"triggers": ["cheer"], "min_amount": 0}
    return admin.call("widget.create", {"type": "alert", "name": "Alerta con diseño", "config": {**base, **config}})


def test_alert_play_carries_every_variable_for_the_design(studio):
    _, admin, overlay = studio
    design = make_design(admin, layers=[{"type": "text", "text": "{user}: {message} ({amount} {amount_label})"}])
    alert = make_alert(admin, design_id=design["id"])
    assert alert["config"]["design_id"] == design["id"]
    admin.call("event.simulate", {"kind": "cheer", "user": "Pepito", "amount": 300, "message": "vamos"})
    played = overlay.wait("alert.play", lambda a: a["widget_id"] == alert["id"])
    assert played["variables"] == {"user": "Pepito", "amount": 300, "message": "vamos", "kind": "cheer",
                                   "kind_label": "Bits", "amount_label": "bits"}


def test_alert_test_button_works_with_a_design(studio):
    _, admin, overlay = studio
    alert = make_alert(admin, design_id=make_design(admin)["id"])
    admin.call("alert.test", {"id": alert["id"]})
    played = overlay.wait("alert.play", lambda a: a["widget_id"] == alert["id"])
    assert played["variables"]["user"] == "UsuarioPrueba" and played["variables"]["kind_label"] == "Bits"


def test_deleting_a_design_returns_its_alerts_to_the_classic_card(studio):
    _, admin, overlay = studio
    design = make_design(admin)
    alert = make_alert(admin, design_id=design["id"])
    other = make_alert(admin, design_id="")
    admin.call("design.delete", {"id": design["id"]})
    fixed = admin.wait("widget.updated", lambda w: w["id"] == alert["id"])
    assert fixed["config"]["design_id"] == ""
    assert other["config"]["design_id"] == ""


# ---------------------------------------------------------------- exportar / importar por HTTP
def test_export_import_roundtrip_carries_uploaded_files(studio):
    client, admin, _ = studio
    image = upload(client, "personaje.png", PNG, "image/png").json()
    sound = upload(client, "ding.mp3", b"ID3" + b"7" * 40, "audio/mpeg").json()
    design = make_design(admin, name="Dragón", sound=sound["url"], layers=[
        {"type": "image", "src": image["url"]}, {"type": "text", "text": "{user}"}])

    res = client.get(f"/api/designs/{design['id']}/export")
    assert res.status_code == 200 and ".alertdesign" in res.headers["content-disposition"]

    imported = client.post("/api/designs/import", files={"file": ("Dragón.alertdesign", res.content)})
    assert imported.status_code == 200
    copy = imported.json()
    assert copy["id"] != design["id"] and copy["name"] == "Dragón"
    assert copy["layers"][1]["text"] == "{user}"
    assert copy["layers"][0]["src"] != image["url"] and copy["sound"] != sound["url"]   # son copias propias
    assert client.get(copy["layers"][0]["src"]).content == PNG
    assert client.get(copy["sound"]).content.startswith(b"ID3")
    assert admin.wait("design.created", lambda d: d["id"] == copy["id"])      # el panel se entera del diseño importado


@pytest.mark.parametrize("name,data", [("x.alertdesign", b"basura"), ("x.json", b'{"format": "otro"}'),
                                       ("x.alertdesign", b"PK\x03\x04roto")])
def test_import_rejects_garbage_with_a_readable_error(client, name, data):
    res = client.post("/api/designs/import", files={"file": (name, data)})
    assert res.status_code == 422 and res.json()["detail"]


def test_export_of_a_missing_design_is_404(client):
    assert client.get("/api/designs/nada/export").status_code == 404


def test_design_http_requires_token_and_same_origin(secured):
    from .test_security import EVIL

    ok = {"X-Admin-Token": "s3cret"}
    assert secured.get("/api/designs/x/export").status_code == 401
    assert secured.post("/api/designs/import", files={"file": ("a.json", b"{}")}).status_code == 401
    assert secured.post("/api/designs/import", files={"file": ("a.json", b"{}")}, headers=ok).status_code == 422
    assert secured.get("/api/designs/x/export", headers={**ok, **EVIL}).status_code == 403
    assert secured.post("/api/designs/import", files={"file": ("a.json", b"{}")}, headers={**ok, **EVIL}).status_code == 403


# ---------------------------------------------------------------- frontend: el servidor lista los tipos de capa
def test_ui_modules_lists_one_renderer_per_layer_type(client):
    urls = client.get("/api/ui-modules/design/layers").json()
    assert sorted(u.rsplit("/", 1)[1] for u in urls) == ["ellipse.js", "image.js", "rect.js", "text.js"]   # _common.js no es una capa


def test_editor_page_is_served_and_fields_declare_their_unit(studio):
    client, admin, _ = studio
    page = client.get("/admin/designs")
    assert page.status_code == 200 and "Editor de diseños" in page.text
    fields = {f["key"]: f for t in admin.snapshot["layer_types"]["types"] if t["key"] == "text" for f in t["fields"]}
    assert fields["width"]["unit"] == "px" and fields["rotation"]["unit"] == "°" and fields["font_size"]["unit"] == "px"
    assert {f["key"]: f["unit"] for f in admin.snapshot["layer_types"]["settings"]}["duration_ms"] == "ms"


def test_size_fields_offer_s_m_l_presets_to_the_panel(studio):
    _, admin, _ = studio
    alert = next(t for t in admin.snapshot["widget_types"] if t["key"] == "alert")
    icon = next(f for f in alert["fields"] if f["key"] == "icon_size")
    assert [p["label"] for p in icon["presets"]] == ["S", "M", "L", "XL"]
    assert all(icon["min"] <= p["value"] <= icon["max"] for p in icon["presets"])      # un atajo nunca se sale del rango
    text = next(t for t in admin.snapshot["layer_types"]["types"] if t["key"] == "text")
    assert next(f for f in text["fields"] if f["key"] == "font_size")["presets"]
