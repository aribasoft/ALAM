import io
import json
import socket
from contextlib import contextmanager
from threading import Timer

import paramiko
from django.conf import settings

from .vault import binding, unseal


class Mismatch(Exception):
    pass


def endpoint(node):
    return f"{node.hostname}|{node.ip_address}|{node.ssh_port}"


@contextmanager
def transport(node):
    timeout = settings.ALAM_SSH_CONNECT_TIMEOUT
    with socket.create_connection(
        (node.ip_address, node.ssh_port), timeout=timeout
    ) as sock:
        with paramiko.Transport(sock) as conn:
            conn.banner_timeout = conn.auth_timeout = conn.channel_timeout = timeout
            # A stalled peer must not extend the overall probe by blocking each stage.
            deadline = Timer(timeout, conn.close)
            deadline.daemon = True
            deadline.start()
            try:
                conn.start_client(timeout=timeout)
                yield conn
            finally:
                deadline.cancel()


def discover(node):
    with transport(node) as conn:
        key = conn.get_remote_server_key()
        return dict(
            algorithm=key.get_name(),
            public_key=key.get_base64(),
            fingerprint=key.fingerprint,
        )


def check(conn, command):
    timeout = settings.ALAM_SSH_CONNECT_TIMEOUT
    with conn.open_session(timeout=timeout) as channel:
        channel.settimeout(timeout)
        channel.exec_command(command)
        if not channel.status_event.wait(timeout):
            raise TimeoutError
        return channel.recv_exit_status() == 0


def execute(node, revision, credential, kind):
    with transport(node) as conn:
        remote = conn.get_remote_server_key()
        if (
            revision.endpoint != endpoint(node)
            or remote.get_base64() != revision.public_key
            or remote.get_name() != revision.algorithm
        ):
            raise Mismatch
        secret = unseal(credential.ciphertext, binding(credential))
        if kind == "probe":
            key = paramiko.Ed25519Key.from_private_key(io.StringIO(secret.decode()))
            conn.auth_publickey(credential.username, key)
            if not conn.is_authenticated():
                raise PermissionError
            return {
                "tcp": True,
                "host_key": True,
                "auth": True,
                "python3": check(conn, "python3 --version"),
                "sudo": check(conn, "sudo -n true"),
            }
    raise ValueError("Unsupported probe")


def parse(events):
    facts = {}
    readings = {}
    completed = False
    for event in events:
        data = event.get("event_data", {})
        if event.get("event") == "playbook_on_stats":
            if (
                any(data["changed"].values())
                or data.get("failures")
                or data.get("dark")
            ):
                raise ValueError
            completed = True
        if event.get("event") != "runner_on_ok":
            continue
        result = data["res"]
        facts.update(result.get("ansible_facts", {}))
        if data["task"] in ("Sample CPU and memory", "Measure root disk"):
            sample = json.loads(result["stdout"])
            for metric in ("cpu_percent", "memory_percent", "disk_percent"):
                if metric in sample and 0 <= sample[metric] <= 100:
                    readings[metric] = sample[metric]
    if not completed:
        raise ValueError("Missing play recap")
    readings.update(
        os=f"{facts['ansible_distribution']} {facts['ansible_distribution_version']}",
        uptime_seconds=int(facts["ansible_uptime_seconds"]),
    )
    if "services" in facts:
        readings["services"] = sorted(
            k for k, v in facts["services"].items() if v.get("state") == "running"
        )
    return {
        "os_family": {"Debian": "debian", "RedHat": "rhel"}.get(
            facts["ansible_os_family"], "unknown"
        ),
        "metrics": readings,
        "hardware": {k: v for k, v in facts.items() if k.startswith("ansible_")},
    }
