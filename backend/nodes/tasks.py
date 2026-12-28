from datetime import timedelta
from time import monotonic

from celery import shared_task
from django.db import transaction
from django.utils.timezone import now

from authentication.models import AuditEvent, User
from authentication.security import grants

from . import ssh
from .models import Node, Operation


def finish(op, node, error, checks, elapsed):
    op.finished_at = now()
    op.state = "failed" if error else "succeeded"
    op.result = {
        "node_id": str(node.pk),
        "status": "unreachable" if error else "online",
        "error": error,
        "checks": checks,
        "latency_ms": elapsed,
        "checked_at": now().isoformat(),
    }
    op.save()
    AuditEvent.objects.create(
        actor_id=op.actor_id,
        actor=op.actor,
        ip_address=op.ip,
        target_type="node",
        target_id=str(node.pk),
        action="node." + op.kind + "." + op.state,
        metadata={"operation_id": str(op.pk), "reason": error},
    )


def busy(node):
    from automation.models import active_for

    if active_for(node):
        return True
    for op in node.operations.filter(state__in=["queued", "running"]):
        if not op.expired:
            return True
        finish(op, node, "expired", {}, 0)
    return False


def dispatch(pk):
    try:
        run.apply_async(args=[str(pk)], retry=False)
    except Exception:
        with transaction.atomic():
            op = (
                Operation.objects.select_for_update()
                .filter(pk=pk, state="queued")
                .first()
            )
            if op:
                finish(op, op.node, "queue_unavailable", {}, 0)


@shared_task(ignore_result=True, soft_time_limit=160, time_limit=180)
def run(pk):
    with transaction.atomic():
        op = Operation.objects.select_for_update().filter(pk=pk, state="queued").first()
        if not op:
            return
        node = op.node
        rev = node.revisions.filter(
            pk=op.revision, active=True, verified_at__isnull=False
        ).first()
        key = node.credentials.filter(
            purpose="automation", version=op.credential_version, username=node.ssh_user
        ).first()
        actor = User.objects.filter(pk=op.actor_id).first()
        if not (
            op.kind == "probe"
            and rev
            and key
            and actor
            and "node:execute" in grants(actor)
            and node.enabled
            and node.host_key_status == "verified"
            and op.created_at > now() - timedelta(minutes=2)
        ):
            finish(op, node, "stale_revision", {}, 0)
            return
        op.state = "running"
        op.save()
    start = monotonic()
    error = None
    result = {}
    try:
        result = ssh.execute(node, rev, key, op.kind)
    except TimeoutError:
        error = "timeout"
    except ssh.paramiko.AuthenticationException:
        error = "authentication_failed"
    except ssh.Mismatch:
        error = "host_key_mismatch"
    except Exception:
        error = "connection_failed" if op.kind == "probe" else "collection_failed"
    with transaction.atomic():
        node = Node.objects.select_for_update().filter(pk=node.pk).first()
        if not node:
            return
        active = node.operations.filter(pk=pk, state="running").first()
        if not active:
            return
        if error == "host_key_mismatch":
            node.host_key_status = "mismatch"
            node.revisions.update(active=False)
        node.status = "unreachable" if error else "online"
        node.last_error = error or ""
        if not error:
            node.last_seen_at = now()
        node.save()
        finish(
            op,
            node,
            error,
            result if op.kind == "probe" else {},
            int((monotonic() - start) * 1000),
        )
