# ADR 0001: Keep Proxmox provisioning outside NetBox

## Status

Accepted

## Context

The homelab needs Proxmox inventory visible in NetBox without making NetBox a
runtime dependency for VM creation, rebuild, or recovery. NetBox-driven webhook
provisioning would put NetBox, event rules, AWX/AAP or a Flask listener, and
custom fields in the critical path for Proxmox lifecycle operations.

That critical path would bypass the broader Proxmox-native ecosystem and add
failure modes that are hard to recover from when NetBox itself is unhealthy.

## Decision

Provision and operate Proxmox resources with Proxmox-direct tools. NetBox may
consume observed inventory and provide IPAM/reference data, but it must not be
the required control plane for creating, changing, or deleting Proxmox VMs,
LXCs, images, disks, or power state.

The preferred NetBox integration is read-only or sync-first inventory import
from Proxmox into NetBox. Guarded operator workflows may use the NetBox API as
the primary lookup for an active target, but must automatically retain a
caller-owned protected inventory fallback. `netbox-proxbox` is the closer fit
for synchronization. `netbox-proxmox-automation` is not part of the target
state unless a future self-service portal explicitly accepts NetBox/webhook/AWX
as a governed provisioning dependency.

## Consequences

- Proxmox lifecycle remains available through OpenTofu, Ansible, Packer,
  cloud-init, the Proxmox API/UI, and other Proxmox-native community tools.
- NetBox outages do not block emergency Proxmox provisioning or recovery.
- NetBox remains useful for IPAM, inventory, queries, documentation, and
  read-only target selection when available.
- Any sync tool or lookup must start conservative: no broad overwrite, no
  write-back to Proxmox, no live target contact from CI, and no secrets or
  topology in Git.
- NetBox-driven provisioning is a separate future decision, not an implied
  extension of inventory sync.

## Rejected alternative

Use NetBox event rules and webhooks as the primary Proxmox lifecycle trigger.
This was rejected for the current homelab because it adds NetBox and webhook
infrastructure to the provisioning critical path and reduces access to simpler
Proxmox-direct workflows.
