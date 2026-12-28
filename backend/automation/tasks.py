from datetime import timedelta
from time import monotonic

from celery import shared_task
from django.db import transaction
from django.utils.timezone import now
from rest_framework.exceptions import APIException

from authentication.models import User
from nodes import ssh
from nodes.models import Node

from .models import ExecutionJob, Playbook
from .runner import AnsibleRunnerBackend, Cancelled, ExecutionBackend
from .service import Blocked, log, transition, validate_claim


def dispatch(pk):
    try:
        execute_job.apply_async(args=[str(pk)], retry=False)
    except Exception:
        with transaction.atomic():
            job = (
                ExecutionJob.objects.select_for_update()
                .filter(pk=pk, status="queued")
                .first()
            )
            if job:
                transition(job, "failed", "queue_unavailable")


@transaction.atomic
def claim(pk):
    job = (
        ExecutionJob.objects.select_for_update().filter(pk=pk, status="queued").first()
    )
    if not job:
        return None
    book = Playbook.objects.select_for_update().get(pk=job.playbook_id)
    try:
        files, identities = validate_claim(job, book)
    except (APIException, Blocked, User.DoesNotExist, KeyError, ValueError):
        transition(job, "failed", "stale_revision")
        return None
    transition(job, "running")
    return job, files, identities


@transaction.atomic
def complete(pk, output, reason):
    job = ExecutionJob.objects.select_for_update().get(pk=pk)
    if job.status == "cancelling":
        transition(job, "cancelled", "cancel_requested")
        return
    if job.status != "running":
        return
    if reason:
        transition(job, "failed", reason)
        return
    success = True
    for target in job.targets.all():
        result = output.get(target.node_id.hex, {"status": "failed"})
        target.status = result["status"]
        target.changed = int(result.get("changed", 0))
        target.failed = int(result.get("failed", 0))
        success &= target.status == "succeeded"
        node = Node.objects.select_for_update().get(pk=target.node_id)
        if result.get("mismatch"):
            node.revisions.update(active=False)
            node.host_key_status = "mismatch"
            target.message = "host_key_mismatch"
        if target.status == "unreachable":
            node.status = "unreachable"
        if target.status == "succeeded":
            node.status = "online"
            node.last_seen_at = now()
            if snapshot := result.get("snapshot"):
                node.os_family = snapshot["os_family"]
                node.snapshots.create(
                    facts={**snapshot, "endpoint": ssh.endpoint(node)}
                )
            if "disk" in result:
                target.message = f"Root disk {float(result['disk']):.2f}%"
        node.save()
        target.save()
        log(
            job,
            f"{target.node_name} · {target.status} · changed {target.changed} · failed {target.failed} {target.message}".strip(),
        )
    transition(
        job, "succeeded" if success else "failed", "" if success else "target_failure"
    )


def execute(pk, backend: ExecutionBackend):
    claimed = claim(pk)
    if not claimed:
        return
    job, files, identities = claimed
    last = monotonic()

    def stop():
        nonlocal last
        active = ExecutionJob.objects.filter(pk=pk, status="running")
        if monotonic() - last >= 10:
            last = monotonic()
            return not active.update(heartbeat=now())
        return not active.exists()

    try:
        output = backend.run(job, files, identities, stop)
        complete(pk, output, "")
    except Cancelled:
        complete(pk, {}, "cancel_requested")
    except TimeoutError:
        complete(pk, {}, "timeout")
    except Exception:
        complete(pk, {}, "runner_failure")


@shared_task(ignore_result=True)
def execute_job(pk):
    execute(pk, AnsibleRunnerBackend())


@shared_task(ignore_result=True)
def reconcile():
    cutoff = now() - timedelta(minutes=3)
    with transaction.atomic():
        stale = ExecutionJob.objects.select_for_update(skip_locked=True).filter(
            status__in=["running", "cancelling"], heartbeat__lt=cutoff
        )
        for job in stale:
            transition(job, "failed", "worker_lost")
        waiting = ExecutionJob.objects.select_for_update(skip_locked=True).filter(
            status="queued", created_at__lt=cutoff
        )
        for job in waiting:
            if job.created_at < now() - timedelta(minutes=15):
                transition(job, "failed", "queue_timeout")
            else:
                transaction.on_commit(lambda pk=job.pk: dispatch(pk))
