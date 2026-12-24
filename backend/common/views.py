from django.http import HttpRequest, JsonResponse

from common.errors import CSRF_MESSAGE, error_body


def csrf_failure(request: HttpRequest, reason: str = "") -> JsonResponse:
    """Django CSRF failures answered with the uniform API error format."""
    return JsonResponse(error_body("CSRF_FAILED", CSRF_MESSAGE), status=403)
