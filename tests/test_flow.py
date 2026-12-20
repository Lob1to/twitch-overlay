"""Flujo completo contra la app real: evento -> metas -> alertas -> mensajes WebSocket.

Los tests comparten la base de datos de la sesión, así que cada uno crea sus propias metas y widgets y solo
mira los suyos (por id).
"""
import pytest

from streamkit.stream_events.domain.stream_event import StreamEvent

from .helpers import Session


@pytest.fixture
def studio(client):
    """Un panel admin y un overlay conectados a la vez."""
    with client.websocket_connect("/ws/admin") as a, client.websocket_connect("/ws/overlay") as o:
        yield client, Session(a), Session(o)


def make_goal(admin, metric="bits", target=1000, name="Meta"):
    return admin.call("goal.create", {"name": name, "metric": metric, "target": target})


def make_alert(admin, **config):
    base = {"triggers": ["cheer"], "min_amount": 0, "title_template": "{amount} BITS", "message_template": "{user}: {message}"}
    return admin.call("widget.create", {"type": "alert", "name": "Alerta test", "config": {**base, **config}})


def goal_state(session, goal_id):
    return session.wait("goal.updated", lambda g: g["id"] == goal_id)


# ---------------------------------------------------------------- el caso principal
def test_cheer_updates_goal_and_plays_alert_on_overlay(studio):
    _, admin, overlay = studio
    goal = make_goal(admin, "bits", 1000)
    alert = make_alert(admin, min_amount=50)

    sent = admin.call("event.simulate", {"kind": "cheer", "user": "Pepito", "amount": 300, "message": "vamos"})
    assert sent["kind"] == "cheer" and sent["amount"] == 300 and sent["source"] == "simulator"

    updated = goal_state(overlay, goal["id"])                      # el overlay se entera sin recargar
    assert (updated["current"], updated["target"], updated["percent"]) == (300, 1000, 30.0)

    played = overlay.wait("alert.play", lambda a: a["widget_id"] == alert["id"])
    assert (played["title"], played["text"], played["user"]) == ("300 BITS", "Pepito: vamos", "Pepito")

    # el admin además ve el evento crudo y el registro de depuración
    assert admin.wait("stream.event", lambda e: e["id"] == sent["id"])["user"] == "Pepito"
    assert admin.wait("debug.event", lambda d: d["name"] == "StreamEventReceived")


def test_cheers_accumulate(studio):
    _, admin, overlay = studio
    goal = make_goal(admin, "bits", 500)
    for amount in (100, 250, 50):
        admin.call("event.simulate", {"kind": "cheer", "amount": amount})
    finals = []
    while not finals or finals[-1] != 400:
        finals.append(goal_state(overlay, goal["id"])["current"])
    assert finals == [100, 350, 400]


def test_alert_respects_min_amount_and_triggers(studio):
    _, admin, overlay = studio
    alert = make_alert(admin, min_amount=50)
    admin.call("event.simulate", {"kind": "cheer", "amount": 10})        # por debajo del mínimo: sin alerta
    admin.call("event.simulate", {"kind": "follow", "user": "Nuevo"})    # otro tipo: sin alerta
    admin.call("event.simulate", {"kind": "cheer", "amount": 60})
    first = overlay.wait("alert.play", lambda a: a["widget_id"] == alert["id"])
    assert first["amount"] == 60


def test_hidden_alert_widget_does_not_fire(studio):
    _, admin, overlay = studio
    hidden = make_alert(admin)
    admin.call("widget.update", {"id": hidden["id"], "visible": False})
    visible = make_alert(admin)
    admin.call("event.simulate", {"kind": "cheer", "amount": 5})
    played = overlay.wait("alert.play", lambda a: a["widget_id"] in (hidden["id"], visible["id"]))
    assert played["widget_id"] == visible["id"]


# ---------------------------------------------------------------- cuánto aporta cada evento a cada meta
@pytest.mark.parametrize("event, expected", [
    ({"kind": "subscribe"}, 1),
    ({"kind": "resub", "amount": 7}, 1),
    ({"kind": "gift", "amount": 5}, 5),
    ({"kind": "gift_received"}, 0),      # ya se contó con el `gift` de quien regala
    ({"kind": "cheer", "amount": 100}, 0),
])
def test_subs_goal_counts_each_kind(studio, event, expected):
    _, admin, overlay = studio
    goal = make_goal(admin, "subs", 100)
    admin.call("event.simulate", event)
    marker = admin.call("goal.add", {"id": goal["id"], "amount": 1000})     # marca para saber que ya pasó todo
    assert marker["current"] == expected + 1000


def test_follows_goal_counts_follows(studio):
    _, admin, overlay = studio
    goal = make_goal(admin, "follows", 10)
    admin.call("event.simulate", {"kind": "follow", "user": "a"})
    admin.call("event.simulate", {"kind": "follow", "user": "b"})
    assert goal_state(overlay, goal["id"])["current"] == 1
    assert goal_state(overlay, goal["id"])["current"] == 2


# ---------------------------------------------------------------- ingesta
def test_duplicate_stream_event_is_ignored(studio):
    client, admin, overlay = studio
    goal = make_goal(admin, "bits", 1000)
    ingest = client.app.state.container.require("stream_events.ingest")
    event = StreamEvent(id="twitch-dup-1", kind="cheer", user="x", amount=100, source="twitch")
    assert client.portal.call(ingest, event) is True
    assert client.portal.call(ingest, event) is False      # Twitch reenvía: no debe sumar dos veces
    assert goal_state(overlay, goal["id"])["current"] == 100
    assert admin.call("goal.add", {"id": goal["id"], "amount": 0})["current"] == 100


def test_simulator_validates_input(studio):
    _, admin, _ = studio
    assert admin.call("event.simulate", {"kind": "no-existe"})["error"]["code"] == "validation_error"
    assert admin.call("event.simulate", {"kind": "cheer", "amount": -5})["error"]["code"] == "validation_error"
    assert admin.call("event.simulate", {"kind": "cheer", "amount": "mucho"})["error"]["code"] == "validation_error"


# ---------------------------------------------------------------- metas
def test_goal_lifecycle(studio):
    _, admin, overlay = studio
    goal = make_goal(admin, "bits", 100, "Mi meta")
    assert overlay.wait("goal.created", lambda g: g["id"] == goal["id"])["name"] == "Mi meta"

    assert admin.call("goal.add", {"id": goal["id"], "amount": 40})["current"] == 40
    assert admin.call("goal.add", {"id": goal["id"], "amount": -100})["current"] == 0      # nunca baja de 0
    assert admin.call("goal.update", {"id": goal["id"], "target": 0})["target"] == 1       # el objetivo mínimo es 1
    admin.call("goal.update", {"id": goal["id"], "target": 500, "current": 120, "name": "Otra"})
    assert admin.call("goal.reset", {"id": goal["id"]})["current"] == 0

    admin.call("goal.delete", {"id": goal["id"]})
    assert overlay.wait("goal.deleted", lambda g: g["id"] == goal["id"])
    assert admin.call("goal.reset", {"id": goal["id"]})["error"]["code"] == "not_found"


def test_goal_rejects_bad_input(studio):
    _, admin, _ = studio
    assert admin.call("goal.create", {"name": "x", "metric": "inexistente"})["error"]["code"] == "validation_error"
    goal = make_goal(admin)
    assert admin.call("goal.add", {"id": goal["id"], "amount": "abc"})["error"]["code"] == "validation_error"
    assert admin.call("goal.update", {"id": goal["id"], "name": "   "})["error"]["code"] == "validation_error"


# ---------------------------------------------------------------- widgets
def test_widget_lifecycle_and_realtime_move(studio):
    _, admin, overlay = studio
    widget = admin.call("widget.create", {"type": "custom", "name": "Texto", "x": 10, "y": 20})
    assert overlay.wait("widget.created", lambda w: w["id"] == widget["id"])["x"] == 10

    moved = admin.call("widget.move", {"id": widget["id"], "x": 500.55, "y": 300, "commit": False})
    assert (moved["x"], moved["y"]) == (500.6, 300)                                        # redondea a 1 decimal
    assert overlay.wait("widget.updated", lambda w: w["id"] == widget["id"])["x"] == 500.6  # el overlay lo ve al instante

    updated = admin.call("widget.update", {"id": widget["id"], "scale": 99, "visible": False, "config": {"text": "Hola"}})
    assert updated["scale"] == 6.0 and updated["visible"] is False and updated["config"]["text"] == "Hola"
    assert updated["config"]["font_size"] == 48              # lo que no se envió conserva su valor

    admin.call("widget.delete", {"id": widget["id"]})
    assert overlay.wait("widget.deleted", lambda w: w["id"] == widget["id"])


def test_widget_update_is_atomic_when_invalid(studio):
    _, admin, _ = studio
    widget = admin.call("widget.create", {"type": "custom", "name": "Original", "x": 10, "y": 10})
    bad = admin.call("widget.update", {"id": widget["id"], "name": "Nuevo", "x": 900, "config": {"text_color": "no-es-color"}})
    assert bad["error"]["code"] == "validation_error"
    again = admin.call("widget.move", {"id": widget["id"], "x": 10, "y": 10})
    assert (again["x"], again["y"]) == (10, 10)
    assert admin.snapshot  # sigue conectado y el widget no quedó a medias:
    assert admin.call("widget.update", {"id": widget["id"]})["name"] == "Original"


def test_widget_validation_errors(studio):
    _, admin, _ = studio
    assert admin.call("widget.create", {"type": "nope"})["error"]["code"] == "validation_error"
    widget = admin.call("widget.create", {"type": "custom"})
    for config in ({"text_color": "red; background:url(x)"}, {"mode": "otro"}, {"image": "javascript:alert(1)"}):
        assert admin.call("widget.update", {"id": widget["id"], "config": config})["error"]["code"] == "validation_error", config
    assert admin.call("widget.update", {"id": "zzz", "x": 1})["error"]["code"] == "not_found"


def test_alert_test_command_only_targets_that_widget(studio):
    _, admin, overlay = studio
    alert = make_alert(admin)
    other = make_alert(admin)
    admin.call("alert.test", {"id": alert["id"]})
    played = overlay.wait("alert.play", lambda a: a["widget_id"] in (alert["id"], other["id"]))
    assert played["widget_id"] == alert["id"]

    goal_widget = admin.call("widget.create", {"type": "goal_bar"})
    assert admin.call("alert.test", {"id": goal_widget["id"]})["error"]["code"] == "validation_error"


def test_goal_widget_complete_text_is_stored(studio):
    _, admin, _ = studio
    w = admin.call("widget.create", {"type": "goal_bar", "config": {"complete_text": "¡META CUMPLIDA!"}})
    assert w["config"]["complete_text"] == "¡META CUMPLIDA!"
    assert admin.call("widget.create", {"type": "goal_bar"})["config"]["complete_text"] == ""


# ---------------------------------------------------------------- lo que recibe cada canal al conectar
def test_snapshots_per_channel(studio):
    _, admin, overlay = studio
    assert {"widgets", "goals", "widget_types", "metrics", "event_kinds", "meta", "twitch", "event_log"} <= set(admin.snapshot)
    assert {t["key"] for t in admin.snapshot["widget_types"]} >= {"goal_bar", "alert", "custom"}
    assert {m["key"] for m in admin.snapshot["metrics"]} >= {"bits", "subs", "follows"}
    assert {"widgets", "goals"} <= set(overlay.snapshot)
    for private in ("twitch", "meta", "event_log"):      # el overlay (OBS) nunca recibe datos del panel
        assert private not in overlay.snapshot


def test_overlay_is_read_only(studio):
    _, admin, overlay = studio
    widget = admin.call("widget.create", {"type": "custom"})
    for command, payload in (("widget.delete", {"id": widget["id"]}), ("event.simulate", {"kind": "cheer"}),
                             ("goal.create", {"metric": "bits"})):
        assert overlay.call(command, payload)["error"]["code"] == "forbidden", command
    assert admin.call("widget.update", {"id": widget["id"]})["id"] == widget["id"]     # sigue existiendo


def test_protocol_edge_cases(client):
    with client.websocket_connect("/ws/admin") as ws:
        s = Session(ws)
        ws.send_text("esto no es json")
        assert ws.receive_json()["payload"]["code"] == "bad_message"
        assert s.call("sistema.apagar")["error"]["code"] == "unknown_command"
        ws.send_json({"type": "ping", "id": "p"})
        assert ws.receive_json()["type"] == "pong"
