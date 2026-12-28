from django.core.management.base import BaseCommand
from django.db import transaction

from authentication.models import AuditEvent
from automation.catalog import sync


class Command(BaseCommand):
    help = "Index reviewed playbook files without enabling them."

    @transaction.atomic
    def handle(self, **options):
        result = sync()
        AuditEvent.objects.create(
            actor="console",
            action="catalog.synced",
            target_type="catalog",
            target_id="local",
            ip_address="127.0.0.1",
            metadata=result,
        )
        self.stdout.write(str(result))
