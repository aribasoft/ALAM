import uuid

from django.db import models
from django.db.models import Q

from nodes.models import Entity

ACTIVE = ("queued", "running", "cancelling")
FINAL = ("succeeded", "failed", "cancelled")
RISKS = ("low", "medium", "high", "critical")


class Playbook(Entity):
    slug = models.SlugField(unique=True, max_length=80)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=500)
    version = models.PositiveIntegerField(default=1)
    digest = models.CharField(max_length=64)
    risk_level = models.CharField(max_length=10, default="high")
    enabled = models.BooleanField(default=False)
    supports_os = models.JSONField(default=list)
    parameter_schema = models.JSONField(default=dict)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(risk_level__in=RISKS), name="catalog_risk"
            )
        ]


class CatalogSync(Entity):
    counts = models.JSONField()


class ExecutionJob(Entity):
    playbook = models.ForeignKey(Playbook, on_delete=models.PROTECT)
    request_revision = models.UUIDField(default=uuid.uuid4)
    frozen = models.JSONField()
    seal = models.CharField(max_length=64)
    actor_id = models.UUIDField(db_index=True)
    created_by = models.CharField(max_length=150)
    ip = models.GenericIPAddressField()
    status = models.CharField(max_length=16, default="queued", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    started_at = models.DateTimeField(null=True)
    finished_at = models.DateTimeField(null=True)
    heartbeat = models.DateTimeField(null=True)
    reason = models.CharField(max_length=80, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=ACTIVE + FINAL), name="execution_state"
            )
        ]
        indexes = [models.Index(fields=["playbook", "-created_at"])]


class JobTarget(Entity):
    job = models.ForeignKey(
        ExecutionJob, on_delete=models.CASCADE, related_name="targets"
    )
    node_id = models.UUIDField(db_index=True)
    node_name = models.CharField(max_length=100)
    status = models.CharField(max_length=16, default="pending")
    changed = models.PositiveIntegerField(default=0)
    failed = models.PositiveIntegerField(default=0)
    message = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["node_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "node_id"], name="one_target_per_job"
            ),
            models.CheckConstraint(
                condition=Q(status__in=("pending", "running", "unreachable") + FINAL),
                name="target_state",
            ),
        ]


class JobLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    job = models.ForeignKey(ExecutionJob, on_delete=models.CASCADE, related_name="logs")
    sequence = models.PositiveIntegerField()
    stream = models.CharField(max_length=8, default="event")
    content = models.TextField()
    truncated = models.BooleanField(default=False)

    class Meta:
        ordering = ["sequence"]
        constraints = [
            models.UniqueConstraint(fields=["job", "sequence"], name="job_sequence")
        ]


def active_for(node):
    return JobTarget.objects.filter(node_id=node.pk, job__status__in=ACTIVE).exists()
