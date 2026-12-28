from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class Role(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True)


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    email = models.EmailField(unique=True)
    role = models.ForeignKey(
        Role, null=True, on_delete=models.PROTECT, related_name="users"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("username"), name="unique_username_lower")
        ]
