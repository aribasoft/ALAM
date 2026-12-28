import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from authentication.factors import master
from authentication.models import Factor
from nodes.models import SshCredential
from nodes.vault import binding, unseal


class Command(BaseCommand):
    help = "Offline rotation. Supply ALAM_MASTER_KEY and ALAM_NEW_MASTER_KEY via the environment."

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            raw = bytes.fromhex(os.environ["ALAM_NEW_MASTER_KEY"])
            if len(raw) != 32:
                raise ValueError
            new = AESGCM(raw)
            old = master()
            for model in (SshCredential, Factor):
                for item in model.objects.select_for_update().iterator():
                    aad = (
                        binding(item) if model is SshCredential else item.user_id.bytes
                    )
                    blob = bytes(item.ciphertext)
                    unseal(blob, aad)
                    nonce = os.urandom(12)
                    dek = old.decrypt(blob[:12], blob[12:60], aad)
                    item.ciphertext = nonce + new.encrypt(nonce, dek, aad) + blob[60:]
                    item.save(update_fields=["ciphertext"])
        except Exception:
            raise CommandError("Rotation failed. All changes rolled back.") from None
        self.stdout.write(
            "Rotation complete. Switch all services to the new master key before restarting."
        )
