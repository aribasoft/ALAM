import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol

from django.conf import settings

from nodes import ssh, vault


class ExecutionBackend(Protocol):
    def run(self, job, files, identities, stop): ...


class Cancelled(Exception):
    pass


def private(path, content):
    path.touch(mode=0o600, exist_ok=False)
    path.write_bytes(content)


def prepare(root, job, files, identities):
    (root / "project").mkdir(mode=0o700)
    for filename, content in files.items():
        private(root / "project" / filename, content)
    hosts = {}
    pins = []
    for node, revision, key in identities:
        alias = "n" + node.pk.hex
        keyfile = root / alias
        private(keyfile, vault.unseal(key.ciphertext, vault.binding(key)))
        host = (
            node.ip_address
            if node.ssh_port == 22
            else f"[{node.ip_address}]:{node.ssh_port}"
        )
        pins.append(f"{host} {revision.algorithm} {revision.public_key}\n")
        hosts[alias] = {
            "ansible_host": node.ip_address,
            "ansible_port": node.ssh_port,
            "ansible_user": node.ssh_user,
            "ansible_private_key_file": str(keyfile),
            "ansible_python_interpreter": "/usr/bin/python3",
        }
    if not hosts:
        raise ValueError
    private(root / "known_hosts", "".join(pins).encode())
    private(root / "inventory.yml", json.dumps({"managed": {"hosts": hosts}}).encode())
    (root / "env").mkdir(mode=0o700)
    private(root / "env" / "extravars", json.dumps(job.frozen["params"]).encode())
    config = {
        "file": job.frozen["slug"] + ".yml",
        "aliases": sorted(hosts),
        "timeout": settings.ALAM_JOB_TIMEOUT_SECONDS,
    }
    private(root / "request.json", json.dumps(config).encode())
    return hosts


def terminate(process, root):
    (root / "stop").touch()
    try:
        process.wait(timeout=4)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def invoke(root, stop):
    env = {
        "HOME": str(root),
        "PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "ANSIBLE_HOST_KEY_CHECKING": "True",
        "ANSIBLE_SSH_ARGS": f"-F /dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile={root}/known_hosts -o GlobalKnownHostsFile=/dev/null -o ControlMaster=no -o ConnectTimeout={settings.ALAM_SSH_CONNECT_TIMEOUT}",
    }
    deadline = time.monotonic() + settings.ALAM_JOB_TIMEOUT_SECONDS
    with subprocess.Popen(
        [sys.executable, "-I", str(Path(__file__).with_name("runner_child.py"))],
        cwd=root,
        env=env,
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        try:
            while process.poll() is None:
                if stop():
                    raise Cancelled
                if time.monotonic() >= deadline:
                    raise TimeoutError
                try:
                    process.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    pass
            return process.returncode
        finally:
            if process.poll() is None:
                terminate(process, root)


def results(events, aliases, slug, rc):
    stats: dict = next(
        (e["event_data"] for e in events if e.get("event") == "playbook_on_stats"), {}
    )
    output = {}
    for alias in aliases:
        failed = stats.get("failures", {}).get(alias, 0)
        changed = stats.get("changed", {}).get(alias, 0)
        unreachable = stats.get("dark", {}).get(alias, 0)
        host_events = [
            e for e in events if e.get("event_data", {}).get("host") == alias
        ]
        mismatch = any(
            "REMOTE HOST IDENTIFICATION HAS CHANGED" in str(e)
            or "Host key verification failed" in str(e)
            for e in host_events
        )
        status = "succeeded"
        if unreachable or mismatch:
            status = "unreachable"
        elif failed or alias not in stats.get("ok", {}) or rc not in (0, 2, 4):
            status = "failed"
        row = {
            "status": status,
            "changed": changed,
            "failed": failed,
            "mismatch": mismatch,
        }
        if status == "succeeded" and slug == "system_info":
            try:
                row["snapshot"] = ssh.parse(
                    host_events
                    + [
                        {
                            "event": "playbook_on_stats",
                            "event_data": {"changed": {alias: changed}},
                        }
                    ]
                )
            except (KeyError, TypeError, ValueError):
                row["status"] = "failed"
        elif status == "succeeded" and slug == "disk_report":
            for event in host_events:
                data = event["event_data"]
                if (
                    event["event"] == "runner_on_ok"
                    and data.get("task") == "Measure root disk"
                ):
                    value = json.loads(data["res"]["stdout"])["disk_percent"]
                    if type(value) in (float, int) and 0 <= value <= 100:
                        row["disk"] = value
        output[alias[1:]] = row
    return output


class AnsibleRunnerBackend:
    def run(self, job, files, identities, stop):
        with TemporaryDirectory(prefix="alam-job-" + job.pk.hex + "-") as directory:
            root = Path(directory)
            aliases = prepare(root, job, files, identities)
            if stop():
                raise Cancelled
            rc = invoke(root, stop)
            events = [
                json.loads(f.read_text())
                for f in root.glob("artifacts/*/job_events/*.json")
            ]
            return results(events, aliases, job.frozen["slug"], rc)
