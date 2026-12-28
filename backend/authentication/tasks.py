from smtplib import SMTPException
from uuid import UUID

from celery import shared_task
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail

from .models import User


@shared_task(
    ignore_result=True,
    autoretry_for=(SMTPException, OSError),
    retry_backoff=True,
    max_retries=3,
)
def deliver_reset(reset_id: str) -> None:
    # Queue only an opaque reference. A superseded request cannot send a usable link.
    user = User.objects.filter(
        reset_id=UUID(reset_id), is_active=True, role__isnull=False
    ).first()
    if not user or not user.email:
        return
    token = default_token_generator.make_token(user)
    link = (
        f"{settings.ALAM_PUBLIC_URL}/reset-password#uid={user.reset_id}&token={token}"
    )
    if settings.EMAIL_BACKEND == "django.core.mail.backends.filebased.EmailBackend":
        from pathlib import Path

        Path(settings.EMAIL_FILE_PATH).mkdir(mode=0o700, parents=True, exist_ok=True)
    send_mail(
        "Reset your ALAM password",
        f"Open this link to choose a new ALAM password within 30 minutes.\n\n{link}\n\nIf you did not request a reset, ignore this email.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )
