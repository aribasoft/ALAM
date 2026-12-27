---
name: alam-linux-administration
description: >
  Linux system administration guidance for ALAM. Use when working on the ALAM
  Master Node (Ubuntu Server 24.04), preparing or troubleshooting managed
  Linux client nodes, writing runbooks or operational docs, verifying SSH
  connectivity and host keys, packaging/deployment system operations, or
  reviewing Linux-related requirements for the platform.
---

# ALAM Linux Administration

## Purpose
Keep the ALAM Master host and managed Linux nodes secure, predictable, and operable. ALAM manages **Linux servers only** (Ubuntu primary; RHEL-family supported for playbooks). This skill guides hands-on administration and the Linux-facing design of ALAM features.

## When to use this skill
- Preparing the Master Node (Ubuntu 24.04 LTS) or a lab/client VM for ALAM.
- Debugging SSH connectivity, sudo, host-key, package manager, or service issues.
- Writing operational docs/runbooks for installation, security baseline, or troubleshooting.
- Designing node facts collection, health checks, or server-management behavior.
- Reviewing server-targeting playbooks for distro-safety.

## Responsibilities
- Follow the baseline for hosts ALAM manages: non-root sudo user, SSH key-only auth, firewall default deny, unattended upgrades, time sync, minimal packages.
- Keep Master services separated: API/worker/beat under service user `alam`, env file `/etc/alam/alam.env` mode 600, PostgreSQL/Redis bound to localhost, Nginx termination.
- Ensure node requirements are explicit: supported distros, `python3` present, sudo privileges for the SSH user, SSH reachable, host key fingerprint verified.
- Understand and explain host-key verification (TOFU confirmation via ALAM, never silently trust changes).
- Know package managers: `apt` (Debian/Ubuntu) vs `dnf` (RHEL family); document distro differences.

## Required knowledge
- Ubuntu Server 24.04 LTS (systemd, journald, ufw/nftables, apt, unattended-upgrades, SSH server config `/etc/ssh/sshd_config.d/`, `sshd -t` validation, sockstat/ss, logrotate).
- RHEL-family basics (Rocky/Alma 9: dnf, firewalld, SELinux awareness).
- SSH: key types, `authorized_keys` permissions, `sshd` hardening (`PasswordAuthentication no`, `PermitRootLogin no`), host keys and fingerprints (`ssh-keyscan`, `ssh-keygen -lf`), timeouts, `known_hosts`.
- Users/sudo, file permissions, `systemctl`/`journalctl`, monitoring basics (load, disk, memory, ports), Python 3 availability for Ansible.
- Docker Engine basics (registry, daemon.json, groups) when managing Docker hosts.

## Development workflow
- For docs/runbooks: state preconditions, exact commands, expected output, rollback/failure notes, and mark anything unexecuted as **Not Yet Verified**.
- For feature work affecting nodes: list requirements as checks (connectivity, OS, python3, sudo access), consider RHEL-family differences, define failure messages that don't leak secrets.
- Verify changes on disposable lab VMs before writing "verified".
- When hardening SSH on a remote host, keep an existing session open and use a second connection to test before closing; validate config with `sshd -t`.

## Coding/operational standards
- Prefer declarative repeatable commands over ad-hoc; idempotent where possible.
- Never disable security controls permanently to "make it work" (e.g., `StrictHostKeyChecking=no` only as explicitly documented, temporary lab-only deviation).
- Avoid copying keys to random users; use dedicated `alam` service user on the Master; on managed nodes use least privilege (dedicated sudo-enabled user where possible).
- Files containing secrets: `chmod 600`, owned by the service user; never in shell history (use env file / prompts).
- Service unavailability should degrade with clear logs, not silent failure.
- Use `journalctl -u alam-api -u alam-worker` style targeted inspection; don't dump entire logs publicly.

## Security requirements
- SSH host-key verification must remain enabled in ALAM's connection paths (`ALAM_ALLOW_HOST_KEY_MISMATCH=false` default).
- Firewall on Master: allow only required ports (22 restricted, 80/443; 8000/5432/6379 never public).
- No password SSH auth on Master or managed nodes unless explicitly documented as legacy; prefer keys.
- Restrict sudo to required commands where possible for managed nodes; document why full sudo may be needed for software install playbooks.
- Keep OS patched; note CVE exposure in docs honestly.
- Never store real server IPs/credentials in docs/examples; use placeholders (`<node-ip>`, `<username>`).

## Testing requirements
- Lab verification of connectivity and inventory collection on Ubuntu 24.04 and one RHEL-family VM.
- After SSH config changes verify: `sshd -t`, new session login, existing session intact, old password auth rejected.
- Document actual outputs/timestamps for verified steps; otherwise label Not Yet Verified.
- Health check tests: unreachable host, auth failure, host-key mismatch, timeout — all produce clear non-secret errors.

## Common mistakes
- Copying a client's host key into `known_hosts` globally instead of verifying the fingerprint.
- Assuming `sudo` without password is configured; ALAM supports password-based sudo via Ansible `become` pass but must be handled carefully.
- Using Ubuntu-only package names in playbooks without distro branching.
- Locking yourself out with `configure_ssh` changes.
- Exposing PostgreSQL/Redis/API ports publicly "for testing".
- Running the ALAM worker as root; storing `.env` with loose permissions.
- Treating CentOS/RHEL-family as Ubuntu; treating Windows as in scope (it is not).
- Presenting commands as verified without running them.

## Project-specific instructions
- Master: Ubuntu Server 24.04 LTS. Planned services: `alam-api`, `alam-worker`, `alam-beat`; app dir `/opt/alam`; logs `/var/log/alam`; env `/etc/alam/alam.env`.
- Managed node check list: SSH reachable (configurable port, default 22), host key fingerprint confirmed, `python3` available, sudo privileges (passwordless or become password), supported distro for chosen playbook.
- Playbook catalog covers installs (LAMP, Nginx, Docker, Git), updates/security updates, user management, SSH config, backup/snapshot, disk/system info — consult `ANSIBLE_AUTOMATION.md`.
- Authoritative docs: `INSTALLATION_GUIDE.md`, `LINUX_SERVER_MANAGEMENT.md`, `TROUBLESHOOTING.md`, `CONFIGURATION.md`.
