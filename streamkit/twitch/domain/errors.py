from streamkit.shared.domain.errors import DomainError


class TwitchAuthError(DomainError):
    """Los tokens no sirven y no se pueden renovar: hay que volver a autorizar la cuenta."""

    code = "twitch_auth"


class TwitchApiError(DomainError):
    """Twitch rechazó una petición (permisos, parámetros, límite de suscripciones...)."""

    code = "twitch_api"


class ConnectionLost(Exception):
    """La conexión EventSub se cayó; el supervisor reintenta con espera creciente."""
