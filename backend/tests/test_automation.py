import os
import socket
import stat
import time
import uuid
from datetime import timedelta
from pathlib import Path
from threading import Thread
from unittest.mock import patch

import pytest
from django.utils.timezone import now
from rest_framework.exceptions import ValidationError
from test_auth import create, signed
from test_nodes import DATA, ROOT, post, private, register
from test_platform import validate

from authentication.models import AuditEvent, Role, User
from automation import catalog, runner, service, tasks
from automation.models import ExecutionJob, Playbook
from nodes.models import Node

pytestmark = pytest.mark.django_db
JOBS = ROOT + "jobs/"
BOOKS = ROOT + "playbooks/"


@pytest.fixture
def actor(settings):
    settings.SECRET_KEY = uuid.uuid4().hex * 2
    settings.ALAM_MASTER_KEY = uuid.uuid4().hex * 2
    Role.objects.get_or_create(name="Admin")
    return signed(create())


def setup(actor, slug="install_git"):
    result = post(actor, BOOKS + "sync/")
    validate(result, "CatalogSync")
    book = actor.patch(BOOKS + slug + "/", {"enabled": True}, format="json")
    validate(book, "CatalogEntry")
    assert book.json()["enabled"]


def launch(actor, node, slug="install_git", key=None):
    return post(
        actor,
        JOBS,
        {"playbook": slug, "params": {}, "targets": {"node_ids": [str(node.pk)]}},
        key,
    )


@pytest.mark.skipif(
    "M4_LAB_KEY" not in os.environ, reason="isolated Ubuntu SSH lab required"
)
def test_install_lab(actor):
    data = {
        **DATA,
        "name": "ubuntu",
        "hostname": "ubuntu",
        "ip_address": "127.0.0.1",
        "ssh_port": int(os.environ["M4_PORT"]),
    }
    assert os.environ["M3_FP_ubuntu"]
    register(actor, data, Path(os.environ["M4_LAB_KEY"]).read_text())
    node = Node.objects.get()
    for slug in ("install_git", "system_info", "disk_report"):
        setup(actor, slug)
        for n in range(2 if slug == "install_git" else 1):
            res = launch(actor, node, slug)
            assert res.status_code == 201, res.json()
            validate(res, "Job")
            pk = res.json()["id"]
            tasks.execute_job(pk)
            job = actor.get(JOBS + pk + "/").json()
            print(slug, pk, job["targets"])
            assert job["status"] == "succeeded"
            if n:
                assert job["targets"][0]["changed"] == 0
    assert node.snapshots.count() == 1


class Fake:
    """Execution backend double. Records the call and returns canned results."""

    def __init__(self, output=None, error=None, hook=None):
        self.output, self.error, self.hook, self.calls = output, error, hook, []

    def run(self, job, files, identities, stop):
        self.calls.append((job, files, identities))
        if self.hook:
            self.hook(job, stop)
        if self.error:
            raise self.error
        if self.output is not None:
            return self.output
        return {
            n.pk.hex: {"status": "succeeded", "changed": 1} for n, _, _ in identities
        }


def host(actor, n=1):
    data = {
        **DATA,
        "name": f"web{n}",
        "hostname": f"web{n}.example",
        "ip_address": f"192.0.2.{n}",
    }
    with patch(
        "nodes.ssh.discover",
        return_value=dict(
            fingerprint=f"fp{n}", algorithm="ssh-ed25519", public_key=f"pin{n}"
        ),
    ):
        register(actor, data, private())
    return Node.objects.get(name=data["name"])


def queued(actor, *nodes, slug="install_git"):
    setup(actor, slug)
    res = post(
        actor,
        JOBS,
        {
            "playbook": slug,
            "params": {},
            "targets": {"node_ids": [str(n.pk) for n in nodes]},
        },
    )
    assert res.status_code == 201, res.json()
    return ExecutionJob.objects.get(pk=res.json()["id"])


def catalog_copy(settings, tmp_path):
    for path in Path(settings.ALAM_PLAYBOOK_DIR).glob("*.yml"):
        (tmp_path / path.name).write_bytes(path.read_bytes())
    settings.ALAM_PLAYBOOK_DIR = str(tmp_path)


def test_sync_never_enables(actor, settings, tmp_path):
    catalog_copy(settings, tmp_path)
    (tmp_path / "linked.yml").symlink_to("/etc/passwd")
    (tmp_path / "surprise.yml").write_text("- hosts: all\n")
    assert post(actor, BOOKS + "sync/").json()["added"] == 4
    assert not Playbook.objects.filter(enabled=True).exists()
    assert not Playbook.objects.filter(slug="linked").exists()
    # A file nobody reviewed is listed but can never be enabled.
    assert (
        actor.patch(
            BOOKS + "surprise/", {"enabled": True, "risk_level": "low"}, format="json"
        ).status_code
        == 400
    )
    setup(actor)
    (tmp_path / "install_git.yml").write_text("- hosts: all\n")
    assert post(actor, BOOKS + "sync/").json() == {
        "added": 0,
        "updated": 1,
        "disabled": 1,
    }
    assert not Playbook.objects.get(slug="install_git").enabled


@pytest.mark.parametrize(
    "slug", ["../install_git", "/etc/passwd", "a/b", "install_git.yml", "a\n", ""]
)
def test_path_traversal(actor, slug):  # SEC-T08
    with pytest.raises(ValidationError):
        catalog.bundle(slug)
    res = post(actor, JOBS, {"playbook": slug, "params": {}, "targets": {}})
    assert res.status_code == 400
    assert AuditEvent.objects.get(action="job.denied").target_id == "invalid"


def test_symlinked_artifact(settings, tmp_path):
    (tmp_path / "install_git.yml").symlink_to("/etc/passwd")
    settings.ALAM_PLAYBOOK_DIR = str(tmp_path)
    with pytest.raises(ValidationError):
        catalog.bundle("install_git")


SCHEMA = {
    "properties": {
        "version": {"type": "string", "maxLength": 8},
        "port": {"type": "integer", "minimum": 1, "maximum": 10},
        "force": {"type": "boolean"},
        "mode": {"type": "string", "enum": ["a", "b"]},
        "ansible_user": {"type": "string"},
    },
    "required": ["version"],
}


def test_params_accepted():
    catalog.validate_params(
        SCHEMA, {"version": "1.2", "port": 10, "force": False, "mode": "a"}, {}
    )


@pytest.mark.parametrize(
    "params",
    [
        {},
        [],
        {"version": "1", "extra": "x"},
        {"version": 1},
        {"version": "123456789"},
        {"version": "{{ x }}"},
        {"version": "1; id"},
        {"version": "1\n"},
        {"version": "1", "port": 0},
        {"version": "1", "port": 11},
        {"version": "1", "port": True},
        {"version": "1", "force": 1},
        {"version": "1", "mode": "c"},
        {"version": "1", "ansible_user": "root"},
    ],
)
def test_params_rejected(params):  # SEC-T10
    with pytest.raises(ValidationError):
        catalog.validate_params(SCHEMA, params, {})


def test_secret_refs_rejected():
    with pytest.raises(ValidationError):
        catalog.validate_params(SCHEMA, {"version": "1"}, {"key": "ref"})


def test_lifecycle(actor):
    node = host(actor)
    setup(actor)
    operator, viewer = signed(create("Operator")), signed(create("Viewer"))
    assert launch(viewer, node).status_code == 403
    assert not ExecutionJob.objects.exists()
    assert post(operator, BOOKS + "sync/").status_code == 403
    res = launch(operator, node)
    assert res.status_code == 201
    validate(res, "Job")
    pk = res.json()["id"]
    assert res.json()["status"] == "queued"
    assert launch(operator, node).status_code == 409
    fake = Fake()
    tasks.execute(pk, fake)
    tasks.execute(pk, fake)
    assert len(fake.calls) == 1
    job = viewer.get(JOBS + pk + "/")
    validate(job, "Job")
    assert job.json()["status"] == "succeeded"
    assert job.json()["targets"][0]["changed"] == 1
    logs = viewer.get(JOBS + pk + "/logs/").json()["results"]
    assert [row["sequence"] for row in logs] == [1, 2, 3, 4]
    rest = viewer.get(JOBS + pk + "/logs/?after_sequence=3").json()["results"]
    assert [row["content"] for row in rest] == ["succeeded"]
    assert post(viewer, JOBS + pk + "/cancel/").status_code == 403
    assert post(operator, JOBS + pk + "/cancel/").status_code == 409
    actions = AuditEvent.objects.filter(target_id=pk).order_by("id")
    assert list(actions.values_list("action", flat=True)) == [
        "job.queued",
        "job.running",
        "job.succeeded",
        "job.cancel_denied",
    ]


def test_denials_are_audited(actor):
    node = host(actor)
    post(actor, BOOKS + "sync/")
    denied = AuditEvent.objects.filter(action="job.denied").order_by("-id")
    assert launch(actor, node).status_code == 409  # Still disabled.
    assert denied[0].metadata["reason"] == "conflict"
    assert launch(actor, node, "missing").status_code == 404
    assert denied[0].metadata["reason"] == "not_found"
    assert launch(actor, node, "x" * 80).status_code == 404
    setup(actor)
    body = {
        "playbook": "install_git",
        "params": {"x": "secret-marker"},
        "targets": {"node_ids": [str(node.pk)]},
    }
    assert post(actor, JOBS, body).status_code == 400
    assert denied[0].metadata["reason"] == "invalid"
    assert "secret-marker" not in str(denied.values())
    actor.patch(BOOKS + "install_git/", {"risk_level": "high"}, format="json")
    assert launch(actor, node).json()["error"]["code"] == "approval_unavailable"
    assert denied.count() == 5
    assert not ExecutionJob.objects.exists()


def test_launch_replay_and_queue_failure(actor, django_capture_on_commit_callbacks):
    node = host(actor)
    setup(actor)
    key = uuid.uuid4()
    with (
        patch("automation.tasks.execute_job.apply_async", side_effect=OSError) as send,
        django_capture_on_commit_callbacks(execute=True),
    ):
        first = launch(actor, node, key=key)
        assert launch(actor, node, key=key).json()["id"] == first.json()["id"]
    send.assert_called_once()
    job = ExecutionJob.objects.get()
    assert (job.status, job.reason) == ("failed", "queue_unavailable")


def drift_book(job):
    Playbook.objects.update(digest="0" * 64)


def drift_endpoint(job):
    Node.objects.update(ssh_port=2222)


def drift_credential(job):
    credential = Node.objects.get().credentials.get()
    credential.version += 1
    credential.save()


def drift_node(job):
    Node.objects.update(enabled=False)


def drift_actor(job):
    User.objects.update(is_active=False)


def drift_role(job):
    User.objects.update(role=Role.objects.get(name="Viewer"))


def drift_seal(job):
    job.frozen["params"] = {"x": 1}
    job.save()


@pytest.mark.parametrize(
    "drift",
    [
        drift_book,
        drift_endpoint,
        drift_credential,
        drift_node,
        drift_actor,
        drift_role,
        drift_seal,
    ],
)
def test_drift_before_claim(actor, drift):  # SEC-T19
    job = queued(actor, host(actor))
    drift(job)
    fake = Fake()
    tasks.execute(job.pk, fake)
    job.refresh_from_db()
    assert (job.status, job.reason) == ("failed", "stale_revision")
    assert not fake.calls
    assert AuditEvent.objects.filter(
        action="job.failed", target_id=str(job.pk)
    ).exists()


def test_group_is_frozen_at_launch(actor):  # SEC-T11, SEC-T19
    first, second = host(actor), host(actor, 2)
    setup(actor)
    group = post(actor, ROOT + "node-groups/", {"name": "web"}).json()["id"]
    Node.objects.filter(pk=first.pk).update(group_id=group)
    res = post(
        actor,
        JOBS,
        {
            "playbook": "install_git",
            "params": {},
            "targets": {"group_ids": [group]},
        },
    )
    assert res.status_code == 201
    Node.objects.filter(pk=second.pk).update(group_id=group)
    fake = Fake()
    tasks.execute(res.json()["id"], fake)
    assert [n.pk for n, _, _ in fake.calls[0][2]] == [first.pk]


def test_partial_failure(actor):
    good, bad, dark = host(actor), host(actor, 2), host(actor, 3)
    job = queued(actor, good, bad, dark)
    output = {
        good.pk.hex: {"status": "succeeded"},
        bad.pk.hex: {"status": "failed", "failed": 1},
        dark.pk.hex: {"status": "unreachable"},
    }
    tasks.execute(job.pk, Fake(output))
    job.refresh_from_db()
    assert (job.status, job.reason) == ("failed", "target_failure")
    assert dict(job.targets.values_list("node_name", "status")) == {
        "web1": "succeeded",
        "web2": "failed",
        "web3": "unreachable",
    }


@pytest.mark.parametrize(
    "error,reason",
    [(TimeoutError(), "timeout"), (RuntimeError("secret-marker"), "runner_failure")],
)
def test_backend_errors(actor, error, reason):
    job = queued(actor, host(actor))
    tasks.execute(job.pk, Fake(error=error))
    job.refresh_from_db()
    assert (job.status, job.reason) == ("failed", reason)
    assert "secret-marker" not in str(list(job.logs.values()))
    assert "secret-marker" not in str(list(AuditEvent.objects.values()))


def test_cancel(actor):
    node = host(actor)
    job = queued(actor, node)
    res = post(actor, f"{JOBS}{job.pk}/cancel/")
    validate(res, "Job")
    assert res.json()["status"] == "cancelled"
    fake = Fake()
    tasks.execute(job.pk, fake)
    assert not fake.calls

    job = queued(actor, node)

    def hook(running, stop):
        assert not stop()
        url = f"{JOBS}{running.pk}/cancel/"
        assert post(actor, url).json()["status"] == "cancelling"
        assert post(actor, url).json()["status"] == "cancelling"
        assert stop()

    tasks.execute(job.pk, Fake(error=runner.Cancelled(), hook=hook))
    job.refresh_from_db()
    assert job.status == "cancelled"
    assert job.targets.get().status == "cancelled"


def test_reconcile(actor, django_capture_on_commit_callbacks):
    lost, waiting, expired = (queued(actor, host(actor, n)) for n in (1, 2, 3))
    old = now() - timedelta(minutes=4)
    ExecutionJob.objects.filter(pk=lost.pk).update(status="running", heartbeat=old)
    ExecutionJob.objects.filter(pk=waiting.pk).update(created_at=old)
    ExecutionJob.objects.filter(pk=expired.pk).update(
        created_at=now() - timedelta(minutes=16)
    )
    with (
        patch("automation.tasks.execute_job.apply_async") as send,
        django_capture_on_commit_callbacks(execute=True),
    ):
        tasks.reconcile()
    send.assert_called_once_with(args=[str(waiting.pk)], retry=False)
    states = {j.pk: (j.status, j.reason) for j in ExecutionJob.objects.all()}
    assert states[lost.pk] == ("failed", "worker_lost")
    assert states[expired.pk] == ("failed", "queue_timeout")
    # A worker that wakes up late cannot overwrite the reconciled state.
    tasks.complete(lost.pk, {}, "")
    lost.refresh_from_db()
    assert lost.reason == "worker_lost"


def test_log_cap(actor, settings):
    job = queued(actor, host(actor))
    settings.ALAM_JOB_LOG_MAX_BYTES = 20
    for _ in range(3):
        service.log(job, "é" * 15)
    rows = list(job.logs.all())
    assert sum(len(r.content.encode()) for r in rows) <= 20
    assert [r.truncated for r in rows] == [False, True]


def test_private_files(actor, tmp_path):  # SEC-T11
    nodes = [host(actor), host(actor, 2)]
    job = queued(actor, nodes[0])
    _, files, identities = tasks.claim(job.pk)
    hosts = runner.prepare(tmp_path, job, files, identities)
    assert list(hosts) == ["n" + nodes[0].pk.hex]
    assert (tmp_path / "known_hosts").read_text() == "192.0.2.1 ssh-ed25519 pin1\n"
    for path in tmp_path.rglob("*"):
        mode = stat.S_IMODE(path.stat().st_mode)
        assert mode == (0o700 if path.is_dir() else 0o600), path
    assert "PRIVATE KEY" not in (tmp_path / "inventory.yml").read_text()


def leftovers(pk):
    marker = ("alam-job-" + pk.hex).encode()
    found = []
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            if marker in path.read_bytes():
                found.append(path)
        except OSError:
            pass
    return found


@pytest.mark.parametrize("mode", ["cancel", "timeout"])
def test_runner_stops_process_tree(actor, settings, tmp_path, monkeypatch, mode):
    """Real Ansible against a server that accepts TCP and never speaks SSH."""
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    settings.ALAM_SSH_CONNECT_TIMEOUT = 60
    with socket.create_server(("127.0.0.1", 0)) as server:
        node = host(actor)
        job = queued(actor, node)
        _, files, identities = tasks.claim(job.pk)
        identities[0][0].ip_address = "127.0.0.1"
        identities[0][0].ssh_port = server.getsockname()[1]
        server.settimeout(20)
        connections = []
        accept = Thread(target=lambda: connections.append(server.accept()))
        accept.start()
        if mode == "timeout":
            settings.ALAM_JOB_TIMEOUT_SECONDS = 5
        expected = TimeoutError if mode == "timeout" else runner.Cancelled
        with pytest.raises(expected):
            runner.AnsibleRunnerBackend().run(
                job,
                files,
                identities,
                lambda: mode == "cancel" and bool(connections),
            )
        accept.join()
        assert connections, "Ansible never opened the SSH connection"
        connections[0][0].close()
    deadline = time.monotonic() + 3
    while leftovers(job.pk) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not leftovers(job.pk)
    assert not list(tmp_path.glob("alam-job-*"))


@pytest.mark.django_db(transaction=True)
def test_competing_workers(actor):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections

    job = queued(actor, host(actor))
    barrier = Barrier(2)
    fake = Fake()

    def work(_):
        try:
            barrier.wait(timeout=10)
            tasks.execute(job.pk, fake)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(work, range(2)))
    assert len(fake.calls) == 1
    job.refresh_from_db()
    assert job.status == "succeeded"


def test_sync_command(capsys):
    from django.core.management import call_command

    call_command("sync_playbooks")
    assert "'added': 3" in capsys.readouterr().out
    assert not Playbook.objects.filter(enabled=True).exists()
    event = AuditEvent.objects.get(action="catalog.synced")
    assert (event.actor, event.metadata["added"]) == ("console", 3)
