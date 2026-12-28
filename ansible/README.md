# Ansible workspace

M1 provides the directory layout. Keep host key checking enabled. Keep live inventory, credentials and generated job files out of Git. Use the ignored run directory for isolated worker artifacts.

Place reviewed playbooks under playbooks/, reusable tasks under roles/ and non-sensitive group defaults under group_vars/. M3 generates private, single-target inventory for system_info.yml and disk_report.yml. M4 runs install_git.yml and other reviewed entries through the job pipeline. A new playbook also needs an entry in backend/automation/catalog.py before it can be enabled. See [automation](../docs/ANSIBLE_AUTOMATION.md).
