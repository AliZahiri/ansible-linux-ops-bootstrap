# Ansible Linux Ops Bootstrap

Production-oriented Ansible baseline for preparing Linux servers for Docker Compose workloads, monitoring, and operational automation.

See the [changelog](CHANGELOG.md) and the [v0.3.0 release notes](docs/releases/v0.3.0.md) for the current scope, validation procedure, compatibility assumptions, and known limitations.

This repository is designed as a practical bootstrap kit for small and medium production environments where teams need repeatable server setup without introducing a full platform stack on day one.

## What This Covers

- Base Linux packages and timezone setup
- Operations user and SSH hardening baseline
- UFW firewall rules
- Docker installation and service enablement
- Node Exporter installation for Prometheus monitoring
- Backup script template for PostgreSQL-style workloads
- Hardening and operations checklist

## Structure

```text
.
├── ansible.cfg
├── group_vars/
│   └── all.yml
├── inventories/
│   └── sample/
│       └── hosts.ini
├── playbooks/
│   ├── backup.yml
│   ├── bootstrap.yml
│   └── monitoring.yml
└── roles/
    ├── backup/
    ├── common/
    ├── docker/
    ├── firewall/
    └── node_exporter/
```

## Quick Start

```bash
cp inventories/sample/hosts.ini inventories/production.ini
ansible-playbook -i inventories/production.ini playbooks/bootstrap.yml
ansible-playbook -i inventories/production.ini playbooks/monitoring.yml
ansible-playbook -i inventories/production.ini playbooks/backup.yml
```

## Lockout-Safe SSH Hardening

SSH hardening is disabled by default. Provision and verify a public key for the
operations user first, then enable the policy in inventory variables:

```yaml
ssh_hardening_enabled: true
ssh_allowed_users:
  - ops
ssh_authorized_keys_path: /home/ops/.ssh/authorized_keys
```

When enabled, the common role refuses to continue unless the allowed-user list
contains `ops_user` and the configured `authorized_keys` file exists, is a
regular file, and is non-empty. It also verifies that the host's primary
configuration includes `/etc/ssh/sshd_config.d/*.conf`. Each drop-in is
syntax-checked before install; the complete SSH configuration must also pass
`sshd -t` before the service is reloaded. Keep a verified management session
open during the first production run and test a second login before closing it.

## Inventory Example

```ini
[app]
app-01 ansible_host=10.10.10.11

[monitoring]
monitoring-01 ansible_host=10.10.10.20
```

## Production Notes

- Use Ansible Vault for secrets.
- Review firewall ports before running against production servers.
- Prefer a non-root SSH user with sudo access.
- Keep backup credentials outside Git.
- Test restore paths, not only backup creation.
- Pin exporter versions and review checksums for stricter environments.

## Validation

CI runs the Python template tests and Ansible syntax checks for every playbook against `inventories/sample/hosts.ini`. Syntax validation installs the declared collections but does not connect to hosts or require production secrets.

To run the Ansible check locally after installing Ansible and the required collections:

```bash
ansible-galaxy collection install -r requirements.yml
for playbook in playbooks/bootstrap.yml playbooks/monitoring.yml playbooks/backup.yml; do
  ansible-playbook --syntax-check -i inventories/sample/hosts.ini "$playbook"
done
```

Parsed task notifications can also be checked against the available handler names:

```bash
python3 scripts/validate_handler_notifications.py examples/handler-contract.example.json
```

The example uses the SSH hardening role's `Validate and reload SSH` listener
name. Replace both arrays with the notifications and resolved handler/listener
names from the playbooks under review.

## Next Iterations

- Add Docker Compose app deployment role
- Add PostgreSQL backup and restore role
- Add Loki/Promtail role
- SSH host-key rotation and staged authentication migration controls are
  validated offline with non-secret evidence; see
  [the rotation evidence gate](docs/daily/ssh-host-key-rotation-evidence-gate.md)
- Add CIS-inspired hardening tasks
