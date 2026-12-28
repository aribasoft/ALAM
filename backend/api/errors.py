from typing import Any

from django.http import HttpRequest, JsonResponse
from rest_framework.response import Response
from rest_framework.views import exception_handler


def envelope(request: HttpRequest, status: int) -> dict:
    code, message = {
        400: ("validation_error", "Invalid request."),
        401: ("authentication_failed", "Authentication required."),
        403: ("permission_denied", "Access denied."),
        404: ("not_found", "Resource not found."),
        405: ("validation_error", "Method not allowed."),
        429: ("rate_limited", "Try again later."),
        503: ("dependency_unavailable", "Service unavailable."),
    }.get(status, ("internal_error", "Internal error."))
    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": request.META["ALAM_REQUEST_ID"],
        }
    }


def handle(exc: Exception, context: dict[str, Any]) -> Response:
    response = exception_handler(exc, context)
    if response is None:
        raise exc
    response.data = envelope(context["request"], response.status_code)
    if hasattr(exc, "get_codes") and exc.get_codes() == "csrf_failed":
        response.data["error"]["code"] = "csrf_failed"
    if hasattr(exc, "get_codes") and exc.get_codes() == "mfa_required":
        response.data["error"]["code"] = "mfa_required"
    if response.status_code == 401:
        response.data["error"]["code"] = "invalid_token"
    if response.status_code == 400 and isinstance(getattr(exc, "detail", None), dict):
        response.data["error"]["details"] = {
            key: value
            for key, value in getattr(exc, "detail", {}).items()
            if key in {"password", "username", "email", "role_id", "otp"}
        }
    return response


def missing(request: HttpRequest, exception: Exception) -> JsonResponse:
    return JsonResponse(envelope(request, 404), status=404)


def failed(request: HttpRequest) -> JsonResponse:
    return JsonResponse(envelope(request, 500), status=500)
