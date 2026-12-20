"""Métricas: cómo un evento del stream suma a una meta.

Cada archivo de este paquete define y registra UNA métrica; se importan solas.
"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from typing import Callable

from streamkit.shared.domain.errors import ValidationError
from streamkit.stream_events.domain.stream_event import StreamEvent


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str
    extract: Callable[[StreamEvent], int]   # cuánto aporta este evento (0 = nada)


metrics: dict[str, Metric] = {}


def register_metric(metric: Metric) -> Metric:
    metrics[metric.key] = metric
    return metric


def get_metric(key: str) -> Metric:
    try:
        return metrics[key]
    except KeyError:
        raise ValidationError(f"Métrica desconocida: {key}") from None


def load_all() -> None:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")
