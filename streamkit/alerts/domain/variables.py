"""Variables que se pueden usar en los textos de una alerta, con un valor de muestra para vistas previas."""
from dataclasses import dataclass


@dataclass(frozen=True)
class AlertVariable:
    key: str
    label: str
    sample: str | int


VARIABLES: tuple[AlertVariable, ...] = (
    AlertVariable("user", "Nombre del usuario", "UsuarioPrueba"),
    AlertVariable("amount", "Cantidad (bits, meses, viewers...)", 100),
    AlertVariable("message", "Mensaje del usuario", "¡Gracias por el stream!"),
    AlertVariable("kind_label", "Tipo de evento (Bits, Follow...)", "Bits"),
    AlertVariable("amount_label", "Unidad de la cantidad (bits, meses...)", "bits"),
    AlertVariable("kind", "Clave interna del evento", "cheer"),
)
