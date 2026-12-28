"""Run in a dedicated interpreter with a minimal environment and no Django secrets."""

import json
import os
import sys
from pathlib import Path

import ansible_runner

if __name__ == "__main__":
    os.umask(0o077)
    root = Path.cwd()
    config = json.loads((root / "request.json").read_text())
    parent = os.getppid()

    def stop():
        return os.getppid() != parent or (root / "stop").exists()

    result = ansible_runner.run(
        private_data_dir=str(root),
        playbook=config["file"],
        inventory=str(root / "inventory.yml"),
        limit=",".join(config["aliases"]),
        quiet=True,
        cancel_callback=stop,
        timeout=config["timeout"],
        settings={"pexpect_timeout": 1, "idle_timeout": config["timeout"]},
    )
    sys.exit(result.rc or (0 if result.status == "successful" else 1))
