from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any

from streamkit.shared.domain.errors import ValidationError
from streamkit.shared.domain.ids import new_id

MAX_VALUE = 1_000_000_000


def _int(value: Any, label: str, lo: int = 0, hi: int = MAX_VALUE) -> int:
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        raise ValidationError(f"{label} debe ser un número entero") from None
    return max(lo, min(hi, n))


@dataclass
class Goal:
    id: str
    name: str
    metric: str
    current: int = 0
    target: int = 100

    @classmethod
    def create(cls, name: str, metric: str, target: int, current: int = 0) -> "Goal":
        goal = cls(id=new_id(), name="", metric=metric)
        goal.rename(name)
        goal.set_target(target)
        goal.set_current(current)
        return goal

    def rename(self, name: Any) -> None:
        text = str(name).strip()[:60]
        if not text:
            raise ValidationError("El nombre de la meta no puede estar vacío")
        self.name = text

    def set_target(self, target: Any) -> None:
        self.target = _int(target, "target", lo=1)

    def set_current(self, current: Any) -> None:
        self.current = _int(current, "current")

    def add(self, amount: Any) -> None:
        self.current = max(0, min(MAX_VALUE, self.current + _int(amount, "amount", lo=-MAX_VALUE)))

    def reset(self) -> None:
        self.current = 0

    @property
    def percent(self) -> float:
        return round(self.current / self.target * 100, 1) if self.target else 0.0

    def snapshot(self) -> "Goal":
        return copy.deepcopy(self)
