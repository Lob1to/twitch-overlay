"""Contenedor de composición: lo único que conoce a todos los módulos.

Cada módulo (`streamkit/<contexto>/module.py`) expone:
    setup(container)            -> crea sus piezas y las conecta (bus, comandos, snapshot, routers)
    async startup(container)    -> opcional, al arrancar la app
    async shutdown(container)   -> opcional, al apagar
"""
from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass, field
from types import ModuleType
from typing import Any

from fastapi import APIRouter

from streamkit.realtime.commands import CommandRegistry
from streamkit.realtime.hub import ConnectionHub
from streamkit.realtime.snapshot import SnapshotRegistry
from streamkit.shared.application.event_bus import EventBus
from streamkit.web.config import Settings

log = logging.getLogger("streamkit.container")

# El orden importa solo para dependencias de servicios (require).
MODULES = (
    "streamkit.stream_events.module",
    "streamkit.twitch.module",
    "streamkit.assets.module",
    "streamkit.widgets.module",
    "streamkit.designs.module",
    "streamkit.goals.module",
    "streamkit.alerts.module",
)


@dataclass
class Container:
    settings: Settings
    bus: EventBus = field(default_factory=EventBus)
    hub: ConnectionHub = field(default_factory=ConnectionHub)
    commands: CommandRegistry = field(default_factory=CommandRegistry)
    snapshots: SnapshotRegistry = field(default_factory=SnapshotRegistry)
    routers: list[APIRouter] = field(default_factory=list)
    _services: dict[str, Any] = field(default_factory=dict)
    _modules: list[ModuleType] = field(default_factory=list)

    # --- servicios públicos entre módulos ---------------------------------------------------
    def provide(self, name: str, service: Any) -> None:
        if name in self._services:
            raise ValueError(f"Servicio duplicado: {name}")
        self._services[name] = service

    def require(self, name: str) -> Any:
        try:
            return self._services[name]
        except KeyError:
            raise RuntimeError(f"Servicio '{name}' no disponible (¿módulo faltante o en mal orden?)") from None

    # --- ciclo de vida ---------------------------------------------------------------------
    def load_modules(self, names: tuple[str, ...] = MODULES) -> None:
        for name in names:
            mod = importlib.import_module(name)
            mod.setup(self)
            self._modules.append(mod)
            log.debug("módulo cargado: %s", name)

    async def startup(self) -> None:
        for mod in self._modules:
            if hasattr(mod, "startup"):
                await mod.startup(self)

    async def shutdown(self) -> None:
        for mod in reversed(self._modules):
            if hasattr(mod, "shutdown"):
                try:
                    await mod.shutdown(self)
                except Exception:  # noqa: BLE001
                    log.exception("shutdown de %s falló", mod.__name__)
