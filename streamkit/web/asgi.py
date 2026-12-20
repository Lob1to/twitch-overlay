"""Punto de entrada ASGI:  uvicorn streamkit.web.asgi:app"""
from streamkit.web.app import create_app

app = create_app()
