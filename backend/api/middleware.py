import json
import logging
from collections.abc import Callable
from uuid import uuid4

from django.http import HttpRequest, HttpResponse


class SafeLog(logging.Filter):
    """Allow structured request fields only. Drop arbitrary messages and tracebacks."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = json.dumps(
            {
                "level": record.levelname,
                "logger": record.name,
                "event": getattr(record, "event", "application"),
                "request_id": getattr(record, "request_id", None),
                "status": getattr(record, "status_code", None),
            }
        )
        record.args = ()
        record.exc_info = record.exc_text = record.stack_info = None
        return True


class RequestID:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = str(uuid4())
        request.META["ALAM_REQUEST_ID"] = request_id
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        response["Cache-Control"] = "no-store"
        logging.getLogger("alam.http").info(
            "request",
            extra={
                "event": "request",
                "request_id": request_id,
                "status_code": response.status_code,
            },
        )
        return response
