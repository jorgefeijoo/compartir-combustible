"""The API always answers errors with the same shape: {code, message, fields}."""
import pytest
from django.http import Http404
from rest_framework import exceptions, serializers
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from common.authentication import SessionAuthenticationWith401
from common.errors import DomainError


def _call(raise_exc: Exception):
    class _View(APIView):
        authentication_classes = [SessionAuthenticationWith401]
        permission_classes = [AllowAny]

        def get(self, request):
            raise raise_exc

    return _View.as_view()(APIRequestFactory().get("/any"))


def test_domain_error_is_rendered_with_its_code_and_message() -> None:
    response = _call(DomainError("X", "Mensaje"))

    assert response.status_code == 400
    assert response.data == {"code": "X", "message": "Mensaje", "fields": {}}


def test_domain_error_keeps_its_http_status_and_fields() -> None:
    response = _call(DomainError("SHIFT_OVERLAP", "Se solapa", status=409, fields={"start": ["Mal"]}))

    assert response.status_code == 409
    assert response.data == {"code": "SHIFT_OVERLAP", "message": "Se solapa", "fields": {"start": ["Mal"]}}


def test_validation_errors_are_reported_per_field_in_spanish() -> None:
    class _Serializer(serializers.Serializer):
        amount = serializers.DecimalField(max_digits=8, decimal_places=2)

    def _raise():
        s = _Serializer(data={})
        s.is_valid(raise_exception=True)

    try:
        _raise()
    except exceptions.ValidationError as exc:
        response = _call(exc)

    assert response.status_code == 400
    assert response.data["code"] == "VALIDATION_ERROR"
    assert response.data["fields"] == {"amount": ["Este campo es requerido."]}
    assert response.data["message"]


@pytest.mark.parametrize(
    ("exc", "status", "code"),
    [
        (exceptions.NotAuthenticated(), 401, "NOT_AUTHENTICATED"),
        (exceptions.PermissionDenied(), 403, "PERMISSION_DENIED"),
        (Http404(), 404, "NOT_FOUND"),
        (exceptions.MethodNotAllowed("PUT"), 405, "METHOD_NOT_ALLOWED"),
    ],
)
def test_framework_errors_use_the_common_shape(exc, status, code) -> None:
    response = _call(exc)

    assert response.status_code == status
    assert response.data["code"] == code
    assert isinstance(response.data["message"], str) and response.data["message"]
    assert response.data["fields"] == {}


def test_csrf_failures_get_their_own_code() -> None:
    response = _call(exceptions.PermissionDenied("CSRF Failed: CSRF token missing."))

    assert response.status_code == 403
    assert response.data["code"] == "CSRF_FAILED"
