"""Domain errors and the uniform API error format.

Every error response has the shape::

    {"code": "SHIFT_OVERLAP", "message": "<texto en español>", "fields": {...}}
"""
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response

VALIDATION_MESSAGE = "Hay datos incorrectos. Revisa los campos marcados."
CSRF_MESSAGE = "Tu sesión ha caducado o la petición no es válida. Recarga la página."

# Friendlier Spanish texts for the framework's own errors, by DRF error code.
FRAMEWORK_MESSAGES = {
    "not_authenticated": "Tienes que iniciar sesión.",
    "authentication_failed": "No se ha podido verificar tu sesión. Vuelve a iniciar sesión.",
    "permission_denied": "No tienes permiso para realizar esta acción.",
    "not_found": "No se ha encontrado lo que buscas.",
    "method_not_allowed": "Esta acción no está permitida.",
    "unsupported_media_type": "El formato de los datos enviados no es válido.",
    "parse_error": "Los datos enviados no son válidos.",
}


class DomainError(Exception):
    """A business rule was broken. Raised by services, rendered by the API."""

    def __init__(
        self,
        code: str,
        message: str,
        status: int = 400,
        fields: dict[str, list[str]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.fields = fields or {}


def error_body(code: str, message: str, fields: dict | None = None) -> dict[str, Any]:
    return {"code": code, "message": message, "fields": fields or {}}


def _plain(detail: Any) -> Any:
    """Turn DRF ErrorDetail structures into plain strings, lists and dicts."""
    if isinstance(detail, dict):
        return {key: _plain(value) for key, value in detail.items()}
    if isinstance(detail, list):
        return [_plain(item) for item in detail]
    return str(detail)


def _validation_response(exc: exceptions.ValidationError) -> Response:
    detail = exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail}
    fields = _plain(detail)
    non_field = fields.get("non_field_errors") or []
    message = non_field[0] if non_field else VALIDATION_MESSAGE
    return Response(error_body("VALIDATION_ERROR", message, fields), status=400)


def exception_handler(exc: Exception, context: dict) -> Response | None:
    """DRF exception handler producing the uniform error format."""
    if isinstance(exc, DomainError):
        return Response(error_body(exc.code, exc.message, exc.fields), status=exc.status)

    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    if isinstance(exc, exceptions.ValidationError):
        return _validation_response(exc)

    if isinstance(exc, exceptions.APIException):
        headers = {}
        if getattr(exc, "auth_header", None):
            headers["WWW-Authenticate"] = exc.auth_header
        if getattr(exc, "wait", None):
            headers["Retry-After"] = str(int(exc.wait))

        raw_code = getattr(exc.detail, "code", None) or exc.default_code
        message = str(exc.detail)
        if isinstance(exc, exceptions.PermissionDenied) and message.startswith("CSRF Failed"):
            code, message = "CSRF_FAILED", CSRF_MESSAGE
        else:
            code = str(raw_code).upper()
            message = FRAMEWORK_MESSAGES.get(str(raw_code), message)
        return Response(error_body(code, message), status=exc.status_code, headers=headers)

    return None
