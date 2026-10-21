# safe_sudo role

Installs a root-owned `/usr/local/sbin/safe-sudo` dispatcher and a sudoers rule
that allows a dedicated operator group to run only that dispatcher without a
password. It does not grant `NOPASSWD:ALL`.

The role is disabled by default. Use the guarded playbook with protected
inventory data:

```bash
ansible-playbook -i /protected/inventory.yml playbooks/safe-sudo.yml \
  -e safe_sudo_targets=proxmox \
  -e safe_sudo_users='["operator"]' \
  -e safe_sudo_apply=true \
  -e safe_sudo_confirmation=apply-safe-sudo \
  --check --diff
```

Apply only after reviewing the check output. The imported dispatcher retains
its explicit operational subcommands. Its Proxmox capability is deliberately
narrow: `safe-sudo pvesh-get` accepts exactly one of `/version`, `/nodes`,
`/storage`, `/cluster/status`, `/cluster/resources`, or
`/nodes/<name>/status` and executes `pvesh get` only.

For the guarded Talos template lifecycle it additionally exposes fixed
`qm-*` capabilities: allocate an ID, upload one `/tmp/talos-installer-<id>.iso`,
create the fixed Q35/OVMF VM, add its fixed 32G disk and installer CD-ROM, and
template it. It never permits arbitrary `qm` arguments. For Talos bootstrap discovery it also exposes only `qm-get-config <numeric-id>` and `ip-address-show <interface>`; the controller derives one bounded private subnet and probes only Talos's maintenance port locally.

The generic `sudo` role remains unchanged; use it for its existing behavior,
not as a substitute for this dispatcher.
