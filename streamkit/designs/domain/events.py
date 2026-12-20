from dataclasses import dataclass

from streamkit.designs.domain.design import Design
from streamkit.shared.domain.events import DomainEvent


@dataclass(frozen=True, kw_only=True)
class DesignCreated(DomainEvent):
    design: Design


@dataclass(frozen=True, kw_only=True)
class DesignChanged(DomainEvent):
    design: Design


@dataclass(frozen=True, kw_only=True)
class DesignDeleted(DomainEvent):
    design_id: str
