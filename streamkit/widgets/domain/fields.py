"""Los campos configurables viven en `shared` (los comparte el contexto de diseños); se reexportan aquí."""
from streamkit.shared.domain.fields import COERCERS, FieldSpec, coerce

__all__ = ["COERCERS", "FieldSpec", "coerce"]
