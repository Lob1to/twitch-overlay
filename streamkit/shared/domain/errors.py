"""Errores de dominio: se convierten en mensajes `error` hacia el cliente."""


class DomainError(Exception):
    code = "domain_error"

    def __init__(self, message: str = ""):
        super().__init__(message or self.code)
        self.message = message or self.code


class NotFound(DomainError):
    code = "not_found"


class ValidationError(DomainError):
    code = "validation_error"


class Forbidden(DomainError):
    code = "forbidden"


class UnknownCommand(DomainError):
    code = "unknown_command"
