import os
import secrets
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
)
from django.core.management import call_command
from rest_framework.exceptions import ValidationError
from test_auth import create, signed
from test_platform import validate

from authentication.models import AuditEvent
from nodes import ssh, tasks, vault
from nodes.models import Node, NodeGroup, Operation, Reservation, resolve_targets
from nodes.serializers import NewNode

pytestmark = pytest.mark.django_db
ROOT = "/api/v1/"
URL = ROOT + "nodes/"
DATA = dict(
    name="web",
    hostname="web.example",
    ip_address="192.0.2.1",
    ssh_port=22,
    ssh_user="alam",
)


def private():
    return (
        Ed25519PrivateKey.generate()
        .private_bytes(Encoding.PEM, PrivateFormat.OpenSSH, NoEncryption())
        .decode()
    )


def post(client, url, data=None, key=None):
    return client.post(
        url, data or {}, format="json", HTTP_IDEMPOTENCY_KEY=str(key or uuid.uuid4())
    )


@pytest.fixture
def admin(settings):
    settings.SECRET_KEY = secrets.token_hex(48)
    settings.ALAM_MASTER_KEY = secrets.token_hex(32)
    return signed(create())


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "bad#"),
        ("hostname", "x\n"),
        ("ssh_user", "root x"),
        ("ssh_user", "x=y"),
        ("ssh_port", 0),
        ("ssh_port", 65536),
        ("tags", ["ok\n"]),
        ("ip_address", "fe80::1%test"),
        ("host_key_status", "verified"),
    ],
)
def test_reject(field, value):
    assert not NewNode(data={**DATA, field: value}).is_valid()


def test_vault(admin, settings, monkeypatch, caplog):
    secret = private()
    payload = {**DATA, "credential": {"type": "ssh_private_key", "private_key": secret}}
    key = uuid.uuid4()
    response = post(admin, URL, payload, key)
    assert response.status_code == 201
    validate(response, "Node")
    assert post(admin, URL, payload, key).json() == response.json()
    assert (
        post(admin, URL, {**payload, "name": "other"}, key).json()["error"]["code"]
        == "idempotency_conflict"
    )
    node = Node.objects.get()
    record = node.credentials.get()
    for value in (
        record.ciphertext,
        response.content,
        caplog.text,
        str(list(AuditEvent.objects.values())),
        str(list(Reservation.objects.values())),
    ):
        assert secret.splitlines()[1] not in str(value)
    with pytest.raises(ValidationError):
        vault.rotate(node, secret, "terminal", "shell")
    with pytest.raises(ValidationError):
        vault.rotate(node, private(), "terminal", "alam")
    old = settings.ALAM_MASTER_KEY
    settings.ALAM_MASTER_KEY = secrets.token_hex(32)
    with pytest.raises(InvalidTag):
        vault.unseal(record.ciphertext, vault.binding(record))
    settings.ALAM_MASTER_KEY = old
    monkeypatch.setenv("ALAM_NEW_MASTER_KEY", secrets.token_hex(32))
    call_command("rotate_master_key")
    settings.ALAM_MASTER_KEY = os.environ["ALAM_NEW_MASTER_KEY"]
    record.refresh_from_db()
    assert vault.unseal(record.ciphertext, vault.binding(record)).decode() == secret
    assert (
        post(
            admin, URL + str(node.pk) + "/credentials/", payload["credential"]
        ).status_code
        == 204
    )
    assert node.credentials.get().version == 2


def test_groups(admin):
    group = post(admin, ROOT + "node-groups/", {"name": "ops"}).json()
    assert post(admin, ROOT + "node-groups/", {"name": "ops\n"}).status_code == 400
    node = Node.objects.create(group_id=group["id"], **DATA)
    assert list(resolve_targets([node.pk], [group["id"]])) == [node]
    viewer = signed(create("Viewer"))
    assert post(viewer, URL, DATA).status_code == 403
    validate(viewer.get(URL + "?search=web"), "NodePage")
    validate(viewer.get(ROOT + "dashboard/summary/"), "Dashboard")
    path = URL + str(node.pk) + "/"
    assert (
        post(signed(create("Operator")), path + "host-key/discover/").status_code == 403
    )
    assert admin.patch(path, {"enabled": False}, format="json").status_code == 200
    assert not resolve_targets([node.pk], [group["id"]]).exists()
    assert admin.delete(ROOT + "node-groups/" + group["id"] + "/").status_code == 204
    assert not NodeGroup.objects.exists()


def register(admin, data, secret):
    res = post(
        admin,
        URL,
        {**data, "credential": {"type": "ssh_private_key", "private_key": secret}},
    )
    path = URL + res.json()["id"] + "/"
    assert post(admin, path + "test-connection/").status_code == 409
    first = post(admin, path + "host-key/discover/").json()
    second = post(admin, path + "host-key/discover/").json()

    def confirm(candidate, fp):
        return post(
            admin,
            path + "host-key/confirm/",
            {"candidate_id": candidate["candidate_id"], "fingerprint": fp},
        )

    assert confirm(first, first["fingerprint"]).status_code == 409
    assert confirm(second, "wrong").status_code == 409
    assert (
        confirm(
            second, os.getenv("M3_FP_" + data["name"], second["fingerprint"])
        ).status_code
        == 200
    )
    return path


def execute(admin, path, kind):
    from automation import catalog
    from automation import tasks as jobs
    from automation.models import ExecutionJob, Playbook

    if kind == "collect-info":
        catalog.sync()
        Playbook.objects.filter(slug="system_info").update(enabled=True)
    key = uuid.uuid4()
    res = post(admin, path + kind + "/", key=key)
    assert res.status_code == 202
    validate(res, "Probe" if kind == "test-connection" else "Job")
    assert post(admin, path + kind + "/", key=key).json() == res.json()
    assert admin.delete(path).status_code == 409
    pk = res.json().get("probe_id") or res.json()["id"]
    if kind == "collect-info":
        jobs.execute_job(pk)
        return ExecutionJob.objects.get(pk=pk)
    tasks.run(pk)
    return Operation.objects.get(pk=pk)


def test_trust(admin):
    with patch(
        "nodes.ssh.discover",
        return_value=dict(fingerprint="fp", algorithm="ssh-ed25519", public_key="test"),
    ):
        path = register(admin, DATA, private())
    with patch("nodes.ssh.execute", return_value={"auth": True}) as fake:
        op = execute(admin, path, "test-connection")
        tasks.run(op.pk)
        fake.assert_called_once()
        validate(admin.get(ROOT + "probes/" + str(op.pk) + "/"), "ProbeState")
    alias = Node.objects.get().pk.hex
    with patch(
        "automation.runner.AnsibleRunnerBackend.run",
        return_value={
            alias: {
                "status": "succeeded",
                "snapshot": {
                    "os_family": "rhel",
                    "metrics": {"os": "Rocky", "uptime_seconds": 0, "cpu_percent": 0},
                },
            }
        },
    ):
        execute(admin, path, "collect-info")
    metrics = admin.get(path + "metrics/")
    validate(metrics, "Snapshot")
    with patch(
        "automation.runner.AnsibleRunnerBackend.run",
        return_value={alias: {"status": "unreachable", "mismatch": True}},
    ):
        execute(admin, path, "collect-info")
    assert admin.get(path + "metrics/").json() == metrics.json()
    assert admin.get(path).json()["collection_status"] == "failed"
    assert (
        post(admin, path + "test-connection/").json()["error"]["code"]
        == "host_key_mismatch"
    )
    assert (
        admin.patch(path, {"ssh_port": 2222}, format="json").json()["host_key_status"]
        == "unverified"
    )
    assert admin.get(path + "metrics/").status_code == 404


@pytest.mark.skipif("M3_LAB_KEY" not in os.environ, reason="requires isolated SSH lab")
@pytest.mark.parametrize("family", ["ubuntu", "rocky"])
def test_lab(admin, family):
    data = {
        **DATA,
        "name": family,
        "hostname": family,
        "ip_address": "127.0.0.1",
        "ssh_port": int(os.environ["M3_PORT_" + family]),
    }
    assert os.environ["M3_FP_" + family]
    path = register(admin, data, Path(os.environ["M3_LAB_KEY"]).read_text())
    assert execute(admin, path, "test-connection").result["checks"]["auth"]
    for _ in range(2):
        op = execute(admin, path, "collect-info")
        assert op.status == "succeeded"
        metrics = admin.get(path + "metrics/")
        validate(metrics, "Snapshot")
        assert family in metrics.json()["os"].lower()
        print(op.pk, metrics.json())
    assert Node.objects.get().snapshots.count() == 2


def test_pre_auth_mismatch():
    from types import SimpleNamespace

    node = Node(**DATA)
    revision = SimpleNamespace(endpoint=ssh.endpoint(node), public_key="verified")
    with (
        patch("nodes.ssh.transport") as transport,
        patch("nodes.ssh.unseal") as decrypt,
    ):
        conn = transport.return_value.__enter__.return_value
        conn.get_remote_server_key.return_value.get_base64.return_value = "changed"
        with pytest.raises(ssh.Mismatch):
            ssh.execute(node, revision, None, "probe")
        decrypt.assert_not_called()
        conn.auth_publickey.assert_not_called()


def test_replay_while_reserved(admin):
    from types import SimpleNamespace

    from django.utils.crypto import salted_hmac

    from nodes.idempotency import once

    user = create("Operator")
    key = str(uuid.uuid4())
    req = SimpleNamespace(
        headers={"Idempotency-Key": key},
        path=URL,
        user=user,
        META={"ALAM_REQUEST_ID": "test"},
    )
    Reservation.objects.create(
        scope=f"{user.pk}:POST:{URL}:{key}",
        digest=salted_hmac("operation", "{}", algorithm="sha256").hexdigest(),
    )
    assert once(req, {}, None, None).data["error"]["code"] == "request_in_progress"
    assert (
        once(req, {"x": 1}, None, None).data["error"]["code"] == "idempotency_conflict"
    )


def test_operator_and_viewer(admin):
    operator = signed(create("Operator"))
    viewer = signed(create("Viewer"))
    path = URL + post(operator, URL, DATA).json()["id"] + "/"
    assert operator.patch(path, {"name": "db"}, format="json").status_code == 200
    assert post(viewer, path + "test-connection/").status_code == 403
    assert post(viewer, path + "credentials/", {}).status_code == 403
    assert operator.delete(path).status_code == 204


def test_dispatch_once(admin, django_capture_on_commit_callbacks):
    with patch(
        "nodes.ssh.discover",
        return_value=dict(fingerprint="fp", algorithm="ssh-ed25519", public_key="test"),
    ):
        path = register(admin, DATA, private())
    key = uuid.uuid4()
    with (
        patch("nodes.tasks.run.apply_async") as send,
        django_capture_on_commit_callbacks(execute=True),
    ):
        for _ in range(2):
            assert post(admin, path + "test-connection/", key=key).status_code == 202
    send.assert_called_once_with(args=[str(Operation.objects.get().pk)], retry=False)
