from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from authentication.models import AuditEvent, Registration, Role, User


class Command(BaseCommand):
    help = "Create the first ALAM administrator from an interactive terminal."

    def add_arguments(self, parser) -> None:
        parser.add_argument("username")

    def handle(self, username, **options) -> None:
        user = User(username=User.normalize_username(username))
        password = getpass("New password: ")
        if not password or password != getpass("Repeat password: "):
            raise CommandError("Passwords must match.")
        try:
            validate_password(password, user)
            user.set_password(password)
            user.full_clean(exclude=["role"])
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        with transaction.atomic():
            user.role = Role.objects.select_for_update().get(name="Admin")
            if User.objects.exists() or Registration.objects.exists():
                raise CommandError("Registration already started or completed.")
            user.save()
            AuditEvent.objects.create(
                actor="console",
                action="user.created",
                target_type="user",
                target_id=str(user.pk),
                ip_address="127.0.0.1",
            )
