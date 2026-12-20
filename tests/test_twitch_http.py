"""Endpoints HTTP de Twitch dentro de la app real (sin salir a internet)."""
from urllib.parse import parse_qs, urlparse


def test_health_lists_twitch_commands(client):
    cmds = client.get("/api/health").json()["commands"]
    assert "twitch.reconnect" in cmds and "twitch.disconnect" in cmds


def test_login_redirects_to_twitch_with_scopes_and_state(client):
    res = client.get("/auth/twitch/login", follow_redirects=False)
    assert res.status_code == 307
    url = urlparse(res.headers["location"])
    q = parse_qs(url.query)
    assert url.netloc == "id.twitch.tv" and q["client_id"] == ["cid"] and q["response_type"] == ["code"]
    assert set(q["scope"][0].split()) == {"bits:read", "channel:read:subscriptions", "moderator:read:followers"}
    assert q["redirect_uri"] == ["http://localhost:8000/auth/twitch/callback"] and q["state"][0]


def test_callback_with_bad_state_is_a_friendly_error(client):
    res = client.get("/auth/twitch/callback?code=abc&state=falso")
    assert res.status_code == 400 and "No se pudo conectar" in res.text


def test_callback_when_user_denies(client):
    res = client.get("/auth/twitch/callback?error=access_denied&error_description=El+usuario+cancel%C3%B3")
    assert res.status_code == 400 and "no autorizó" in res.text


def test_admin_websocket_gets_twitch_snapshot_and_status(client):
    with client.websocket_connect("/ws/admin") as ws:
        snap = ws.receive_json()["payload"]
        assert snap["twitch"]["configured"] is True and snap["twitch"]["state"] == "disconnected"
        ws.send_json({"type": "twitch.disconnect", "payload": {}, "id": "1"})
        seen = [ws.receive_json() for _ in range(1)]
        assert seen[0]["type"] == "ack" and seen[0]["payload"]["state"] == "disconnected"


def test_overlay_cannot_run_twitch_commands(client):
    with client.websocket_connect("/ws/overlay") as ws:
        snap = ws.receive_json()["payload"]
        assert "twitch" not in snap               # el overlay nunca recibe datos de la cuenta
        ws.send_json({"type": "twitch.disconnect", "payload": {}, "id": "1"})
        assert ws.receive_json()["payload"]["code"] == "forbidden"
