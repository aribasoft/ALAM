import json

from django.conf import settings
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.timezone import now
from rest_framework.exceptions import PermissionDenied, ValidationError

from authentication.models import AuditEvent, User
from authentication.security import grants, needs_mfa
from nodes import ssh
from nodes.models import Node, NodeGroup, resolve_targets

from . import catalog
from .models import ExecutionJob, JobLog, JobTarget


class Blocked(Exception):
    def __init__(self, code="conflict"):
        self.code = code


def audit(job, action, reason="", actor=None):
    AuditEvent.objects.create(
        actor_id=actor.pk if actor else job.actor_id,
        actor=actor.username if actor else job.created_by,
        action="job." + action,
        target_type="job",
        target_id=str(job.pk),
        metadata={"reason": reason, "revision": str(job.request_revision)},
        ip_address=job.ip,
    )


def log(job, line):
    # Only internal event templates and typed counters reach storage. Never copy raw module output.
    previous = job.logs.last()
    if previous and previous.truncated:
        return
    space = settings.ALAM_JOB_LOG_MAX_BYTES - sum(
        len(v.encode()) for v in job.logs.values_list("content", flat=True)
    )
    if space <= 0:
        if previous:
            previous.truncated = True
            previous.save(update_fields=["truncated"])
        return
    raw = line.encode()
    JobLog.objects.create(
        job=job,
        sequence=previous.sequence + 1 if previous else 1,
        content=raw[:space].decode(errors="ignore") or "?",
        truncated=len(raw) > space,
    )


def transition(job, status, reason="", actor=None):
    job.status = status
    job.reason = reason
    if status == "running":
        job.started_at = job.heartbeat = now()
        job.targets.update(status="running")
    elif status not in ("queued", "cancelling"):
        job.finished_at = now()
        job.targets.filter(status__in=["pending", "running"]).update(
            status=status, message=reason
        )
    job.save()
    log(job, status + (" · " + reason if reason else ""))
    audit(job, status, reason, actor)


def credential(node):
    if not node.enabled:
        raise Blocked()
    if node.host_key_status == "mismatch":
        raise Blocked("host_key_mismatch")
    revision = node.revisions.filter(
        active=True, verified_at__isnull=False, endpoint=ssh.endpoint(node)
    ).first()
    if not revision or node.host_key_status != "verified":
        raise Blocked("host_key_unverified")
    key = node.credentials.filter(purpose="automation", username=node.ssh_user).first()
    if not key:
        raise Blocked()
    return node, revision, key


def freeze(book, identities, params, refs):
    return {
        "slug": book.slug,
        "name": book.name,
        "risk_level": book.risk_level,
        "version": book.version,
        "digest": book.digest,
        "schema": book.parameter_schema,
        "params": params,
        "secret_refs": refs,
        "targets": [
            {
                "id": str(node.pk),
                "endpoint": ssh.endpoint(node),
                "revision": str(revision.pk),
                "credential": str(key.pk),
                "version": key.version,
                "user": key.username,
            }
            for node, revision, key in identities
        ],
    }


def signature(job):
    payload = [
        str(job.pk),
        str(job.actor_id),
        str(job.playbook_id),
        str(job.request_revision),
        job.frozen,
    ]
    return salted_hmac(
        "execution", json.dumps(payload, sort_keys=True), algorithm="sha256"
    ).hexdigest()


def submit(request, book, data):
    if catalog.gated(book):
        raise Blocked("approval_unavailable")
    if not book.enabled:
        raise Blocked()
    catalog.verify(book)
    refs = data.get("secret_refs", {})
    catalog.validate_params(book.parameter_schema, data["params"], refs)
    targets = data["targets"]
    ids = targets.get("node_ids", [])
    groups = targets.get("group_ids", [])
    if NodeGroup.objects.filter(pk__in=groups).count() != len(groups):
        raise ValidationError
    nodes = list(resolve_targets(ids, groups).select_for_update())
    if not nodes or not set(ids).issubset({n.pk for n in nodes}):
        raise ValidationError
    from nodes.tasks import busy

    if any(busy(n) for n in nodes):
        raise Blocked()
    identities = [credential(n) for n in nodes]
    job = ExecutionJob(
        actor_id=request.user.pk,
        created_by=request.user.username,
        ip=request.META["REMOTE_ADDR"],
        playbook=book,
        frozen=freeze(book, identities, data["params"], refs),
    )
    job.seal = signature(job)
    job.save()
    JobTarget.objects.bulk_create(
        [JobTarget(job=job, node_id=n.pk, node_name=n.name) for n in nodes]
    )
    transition(job, "queued")
    return job


def validate_claim(job, book):
    user = User.objects.select_for_update().get(pk=job.actor_id)
    if (
        not {"job:create", "node:execute", "playbook:read"} <= grants(user)
        or needs_mfa(user)
        or user.must_change_password
    ):
        raise PermissionDenied
    if (
        not book.enabled
        or catalog.gated(book)
        or not constant_time_compare(signature(job), job.seal)
    ):
        raise Blocked()
    files = catalog.verify(book)
    ids = list(job.targets.values_list("node_id", flat=True))
    nodes = Node.objects.select_for_update().filter(pk__in=ids).order_by("pk")
    identities = [credential(node) for node in nodes]
    params = job.frozen["params"]
    refs = job.frozen["secret_refs"]
    catalog.validate_params(book.parameter_schema, params, refs)
    if (
        len(ids) != len(identities)
        or not ids
        or freeze(book, identities, params, refs) != job.frozen
    ):
        raise Blocked()
    return files, identities
