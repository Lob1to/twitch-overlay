"""Seguridad: origen de las peticiones, token de admin, clave del overlay y archivos subidos."""
import pytest
from starlette.websockets import WebSocketDisconnect

from streamkit.shared.infrastructure.origin import host_of, origin_allowed

EVIL = {"origin": "http://evil.example"}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


# ---------------------------------------------------------------- regla de origen (unidad)
@pytest.mark.parametrize("origin, host, allowed, expected", [
    (None, "localhost:8000", (), True),                                  # curl, scripts, tests
    ("http://localhost:8000", "localhost:8000", (), True),               # el propio panel
    ("http://LOCALHOST:8000", "localhost:8000", (), True),
    ("http://192.168.1.20:8000", "192.168.1.20:8000", (), True),         # panel abierto por IP de la red local
    ("https://overlay.midominio.com", "127.0.0.1:8000", ("overlay.midominio.com",), True),   # detrás de un proxy
    ("http://evil.example", "localhost:8000", (), False),
    ("http://localhost:9999", "localhost:8000", (), False),              # otro puerto = otra aplicación
    ("null", "localhost:8000", (), False),                               # páginas con origen opaco
    ("garbage", "localhost:8000", (), False),
])
def test_origin_rule(origin, host, allowed, expected):
    assert origin_allowed(origin, host, frozenset(allowed)) is expected


def test_host_of_normalizes():
    assert host_of("https://Ejemplo.com:8443/ruta") == "ejemplo.com:8443"
    assert host_of("ejemplo.com") == "ejemplo.com"
    assert host_of("") == ""


# ---------------------------------------------------------------- sin token (configuración por defecto)
def test_foreign_page_cannot_open_admin_websocket(client):
    with client.websocket_connect("/ws/admin", headers=EVIL) as ws:
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
    assert closed.value.code == 4403


def test_same_origin_admin_websocket_works(client):
    with client.websocket_connect("/ws/admin", headers={"origin": "http://testserver"}) as ws:
        assert "widgets" in ws.receive_json()["payload"]


def test_foreign_page_cannot_upload_or_list(client):
    files = {"file": ("x.png", PNG, "image/png")}
    assert client.post("/api/uploads", files=files, headers=EVIL).status_code == 403
    assert client.get("/api/assets", headers=EVIL).status_code == 403
    assert client.post("/api/uploads", files=files).status_code == 200          # sin Origin (curl): permitido


def test_overlay_websocket_stays_open_for_obs(client):
    with client.websocket_connect("/ws/overlay", headers={"origin": "http://otra-maquina"}) as ws:
        assert "widgets" in ws.receive_json()["payload"]


# ---------------------------------------------------------------- con token y clave
@pytest.fixture
def secured(monkeypatch):
    from fastapi.testclient import TestClient

    from streamkit.web.app import create_app
    from streamkit.web.config import get_settings

    monkeypatch.setenv("ADMIN_TOKEN", "s3cret")
    monkeypatch.setenv("OVERLAY_KEY", "k3y")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as c:
            yield c
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


def closed_with(client, url):
    with client.websocket_connect(url) as ws:
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
    return closed.value.code


def test_admin_websocket_requires_token(secured):
    assert closed_with(secured, "/ws/admin") == 4401                 # el navegador ve 4401 y pide el token
    assert closed_with(secured, "/ws/admin?token=mal") == 4401
    with secured.websocket_connect("/ws/admin?token=s3cret") as ws:
        snap = ws.receive_json()["payload"]
        assert snap["meta"]["overlay_key"] == "k3y"


def test_overlay_websocket_requires_key(secured):
    assert closed_with(secured, "/ws/overlay") == 4401
    assert closed_with(secured, "/ws/overlay?key=mal") == 4401
    with secured.websocket_connect("/ws/overlay?key=k3y") as ws:
        assert "widgets" in ws.receive_json()["payload"]


def test_http_api_requires_token(secured):
    assert secured.get("/api/assets").status_code == 401
    assert secured.get("/api/assets", headers={"X-Admin-Token": "mal"}).status_code == 401
    assert secured.get("/api/assets", headers={"X-Admin-Token": "s3cret"}).status_code == 200
    assert secured.get("/api/assets?token=s3cret").status_code == 200
    assert secured.get("/api/twitch/status").status_code == 401
    assert secured.get("/auth/twitch/login", follow_redirects=False).status_code == 401


def test_token_does_not_excuse_a_foreign_origin(secured):
    # aunque la página ajena supiera el token, el origen se rechaza primero
    with secured.websocket_connect("/ws/admin?token=s3cret", headers=EVIL) as ws:
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
    assert closed.value.code == 4403
    assert secured.get("/api/assets", headers={"X-Admin-Token": "s3cret", **EVIL}).status_code == 403


# ---------------------------------------------------------------- archivos subidos
def upload(client, name, data, mime="application/octet-stream"):
    return client.post("/api/uploads", files={"file": (name, data, mime)})


def test_upload_accepts_images_and_audio(client):
    res = upload(client, "Mi Logo (1).PNG", PNG, "image/png")
    assert res.status_code == 200
    item = res.json()
    assert item["kind"] == "image" and item["url"].startswith("/media/Mi-Logo-1-") and item["url"].endswith(".png")
    assert client.get(item["url"]).content == PNG
    assert upload(client, "sonido.mp3", b"ID3" + b"0" * 20).json()["kind"] == "audio"
    listing = client.get("/api/assets").json()
    assert any(i["url"] == item["url"] for i in listing["uploads"])
    assert any(i["url"] == "/static/icons/microphone.svg" for i in listing["builtin"])   # el micrófono viene incluido


@pytest.mark.parametrize("name", ["pagina.html", "script.js", "programa.exe", "sin_extension", "doble.png.php"])
def test_upload_rejects_dangerous_or_unknown_formats(client, name):
    assert upload(client, name, b"<script>alert(1)</script>").status_code == 422


def test_upload_rejects_empty_and_oversized(client):
    assert upload(client, "vacio.png", b"").status_code == 422
    assert upload(client, "grande.png", b"0" * (8 * 1024 * 1024 + 10)).status_code == 422


def test_uploaded_svg_is_served_sandboxed(client):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    url = upload(client, "malo.svg", svg, "image/svg+xml").json()["url"]
    res = client.get(url)
    assert "sandbox" in res.headers["content-security-policy"] and "default-src 'none'" in res.headers["content-security-policy"]
    assert res.headers["x-content-type-options"] == "nosniff"


def test_delete_upload_cannot_escape_the_folder(client):
    assert client.delete("/api/uploads/..%2F..%2Fdb.sqlite3").status_code in (404, 405)
    name = upload(client, "borrar.png", PNG).json()["name"]
    assert client.delete(f"/api/uploads/{name}").status_code == 200
    assert client.delete(f"/api/uploads/{name}").status_code == 404


def test_ui_module_listing_is_restricted(client):
    assert client.get("/api/ui-modules/widgets").status_code == 200
    assert "/static/js/widgets/goal_bar.js" in client.get("/api/ui-modules/widgets").json()
    for folder in ("..", "../../streamkit", "admin", "core"):
        assert client.get(f"/api/ui-modules/{folder}").status_code == 404
