from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class Role(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True)


class User(AbstractUser):
    must_change_password = models.BooleanField(default=False)
    reset_id = models.UUIDField(unique=True, null=True, blank=True, editable=False)
    auditor = models.BooleanField(default=False)
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    email = models.EmailField(unique=True, null=True, blank=True)
    role = models.ForeignKey(
        Role, null=True, on_delete=models.PROTECT, related_name="users"
    )

    def save(self, *args, **kwargs) -> None:
        self.email = self.email.strip().lower() if self.email else None
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("username"), name="unique_username_lower"),
            models.UniqueConstraint(Lower("email"), name="unique_email_lower"),
        ]


class LoginSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="logins")
    refresh_jti = models.CharField(max_length=64)
    expires_at = models.DateTimeField(db_index=True)
    revoked = models.BooleanField(default=False)
    verified_until = models.DateTimeField(null=True)


class Factor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    ciphertext = models.BinaryField()
    enabled = models.BooleanField(default=False)
    setup_session = models.UUIDField()
    created_at = models.DateTimeField(auto_now=True)
    last_step = models.BigIntegerField(default=-1)
    recovery_hashes = models.JSONField(default=list)


class AuditEvent(models.Model):
    id = models.BigAutoField(primary_key=True)
    actor_id = models.UUIDField(null=True, db_index=True)
    actor = models.CharField(max_length=150)
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=32)
    target_id = models.CharField(max_length=64)
    metadata = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class Registration(models.Model):
    """One row for the installation. Lock the built-in Admin role before writes."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    completed = models.BooleanField(default=False)
