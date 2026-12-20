"""Entorno de pruebas: datos en una carpeta temporal y sin datos de ejemplo."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="streamkit-tests-")
os.environ["STREAMKIT_DATA_DIR"] = _tmp
os.environ["SEED_DEMO"] = "false"
os.environ["ADMIN_TOKEN"] = ""
os.environ["OVERLAY_KEY"] = ""
os.environ["TWITCH_CLIENT_ID"] = "cid"
os.environ["TWITCH_CLIENT_SECRET"] = "secret"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client():
    from streamkit.web.app import create_app

    with TestClient(create_app()) as c:
        yield c
