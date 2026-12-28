# Ansible workspace

M1 provides the directory layout. Keep host key checking enabled. Keep live inventory, credentials and generated job files out of Git. Use the ignored run directory for isolated worker artifacts.

Place reviewed playbooks under playbooks/, reusable tasks under roles/ and non-sensitive group defaults under group_vars/. Inventory generation and the first read-only playbooks are planned for M3–M4. See [automation](../docs/ANSIBLE_AUTOMATION.md).
