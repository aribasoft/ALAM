import json
from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.utils.crypto import salted_hmac
from django.utils.timezone import now
from rest_framework.exceptions import ValidationError

from authentication.views import failure

from .models import Reservation


def once(request, data, mutate, respond):
    try:
        key = UUID(request.headers.get("Idempotency-Key", ""))
    except ValueError:
        raise ValidationError("Idempotency-Key required.") from None
    scope = f"{request.user.pk}:POST:{request.path.lower()}:{key}"
    digest = salted_hmac(
        "operation", json.dumps(data, sort_keys=True, default=str), algorithm="sha256"
    ).hexdigest()
    # Publish only a protected fingerprint so contenders can distinguish a conflict.
    Reservation.objects.filter(
        pk=scope, created_at__lt=now() - timedelta(hours=24)
    ).delete()
    token, created = Reservation.objects.get_or_create(
        scope=scope, defaults={"digest": digest}
    )
    if token.digest != digest:
        return failure(
            request, 409, "idempotency_conflict", "Key used for different input."
        )
    if token.resource:
        return respond(token.resource)
    if not created and token.created_at > now() - timedelta(minutes=2):
        return failure(request, 409, "request_in_progress", "Request in progress.")
    try:
        with transaction.atomic():
            token = Reservation.objects.select_for_update().get(pk=scope)
            if token.resource:
                return respond(token.resource)
            resource = mutate()
            if not isinstance(resource, UUID):
                token.delete()
                return resource
            token.resource = resource
            token.save()
            return respond(resource)
    except Exception:
        Reservation.objects.filter(
            pk=scope, resource=None, created_at=token.created_at
        ).delete()
        raise
