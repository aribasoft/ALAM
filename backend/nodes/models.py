import uuid
from datetime import timedelta

from django.db import models
from django.db.models import Q
from django.utils import timezone


class Entity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class NodeGroup(Entity):
    name = models.CharField(max_length=100, unique=True)


class Node(Entity):
    name = models.CharField(max_length=100, unique=True)
    hostname = models.CharField(max_length=253)
    ip_address = models.GenericIPAddressField()
    ssh_port = models.PositiveIntegerField(default=22)
    ssh_user = models.CharField(max_length=32)
    group = models.ForeignKey(NodeGroup, null=True, on_delete=models.SET_NULL)
    tags = models.JSONField(default=list)
    enabled = models.BooleanField(default=True)
    status = models.CharField(max_length=16, default="unknown", db_index=True)
    host_key_status = models.CharField(max_length=16, default="unverified")
    os_family = models.CharField(max_length=20, default="unknown")
    last_seen_at = models.DateTimeField(null=True)
    last_error = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(ssh_port__range=(1, 65535)), name="node_port"
            ),
            models.UniqueConstraint(
                fields=["ip_address", "ssh_port"], name="unique_endpoint"
            ),
            models.CheckConstraint(
                condition=Q(status__in=["unknown", "online", "unreachable", "offline"]),
                name="node_health",
            ),
            models.CheckConstraint(
                condition=Q(host_key_status__in=["verified", "unverified", "mismatch"]),
                name="node_trust",
            ),
        ]


class SshCredential(Entity):
    node = models.ForeignKey(Node, related_name="credentials", on_delete=models.CASCADE)
    purpose = models.CharField(max_length=16, default="automation")
    username = models.CharField(max_length=32)
    fingerprint = models.CharField(max_length=120)
    ciphertext = models.BinaryField()
    version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["node", field], name="identity_" + field)
            for field in ("purpose", "username", "fingerprint")
        ] + [
            models.CheckConstraint(
                condition=Q(purpose__in=["automation", "terminal"]),
                name="credential_purpose",
            )
        ]


class HostKeyRevision(Entity):
    node = models.ForeignKey(Node, related_name="revisions", on_delete=models.CASCADE)
    endpoint = models.CharField(max_length=320)
    algorithm = models.CharField(max_length=80)
    public_key = models.TextField()
    fingerprint = models.CharField(max_length=120)
    discovered_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True)
    verifier = models.UUIDField(null=True)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["node"], condition=Q(active=True), name="one_current_revision"
            )
        ]


class NodeSnapshot(models.Model):
    id = models.BigAutoField(primary_key=True)
    node = models.ForeignKey(Node, related_name="snapshots", on_delete=models.CASCADE)
    collected_at = models.DateTimeField(default=timezone.now)
    facts = models.JSONField()

    class Meta:
        indexes = [models.Index(fields=["node", "-collected_at"])]


class Operation(Entity):
    node = models.ForeignKey(Node, related_name="operations", on_delete=models.CASCADE)
    revision = models.UUIDField()
    credential_version = models.PositiveIntegerField()

    @property
    def expired(self):
        return self.state in (
            "queued",
            "running",
        ) and self.created_at <= timezone.now() - timedelta(minutes=5)

    kind = models.CharField(max_length=16)
    actor_id = models.UUIDField()
    actor = models.CharField(max_length=150)
    ip = models.GenericIPAddressField()
    state = models.CharField(max_length=16, default="queued")
    result = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["node"],
                condition=Q(state__in=["queued", "running"]),
                name="single_node_operation",
            )
        ]


class Reservation(models.Model):
    scope = models.CharField(primary_key=True, max_length=200)
    digest = models.CharField(max_length=64)
    resource = models.UUIDField(null=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)


def resolve_targets(node_ids, group_ids):
    return Node.objects.filter(
        Q(pk__in=node_ids) | Q(group_id__in=group_ids), enabled=True
    ).order_by("pk")
