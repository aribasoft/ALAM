import secrets
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from authentication.models import AuditEvent, Registration, Role, User


class Command(BaseCommand):
    help = "Issue or replace the 30-minute first Admin registration code."

    def handle(self, **options) -> None:
        code = secrets.token_urlsafe(24)
        with transaction.atomic():
            Role.objects.select_for_update().get(name="Admin")
            if (
                User.objects.exists()
                or Registration.objects.filter(completed=True).exists()
            ):
                raise CommandError("Registration is closed.")
            Registration.objects.update_or_create(
                pk=1,
                defaults={
                    "digest": salted_hmac(
                        "registration", code, algorithm="sha256"
                    ).hexdigest(),
                    "expires_at": timezone.now() + timedelta(minutes=30),
                },
            )
            AuditEvent.objects.create(
                actor="console",
                action="registration.issued",
                target_type="installation",
                target_id="1",
                ip_address="127.0.0.1",
            )
        self.stdout.write(code)
