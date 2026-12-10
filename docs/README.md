# Documentation index

Repository-owned operational and engineering contracts:

- [Ansible engineering standards](ansible-engineering-standards.md) — canonical
  safety tiers, role/playbook boundaries, implementation rules, evidence, and
  exceptions.
- [Ansible modernization risk report](ansible-modernization-risk-report.md) —
  first-party inventory, safety classification, evidence matrix, and approval
  requirements.
- [Ansible modernization boundaries](ansible-modernization-boundaries.md) —
  approval-gated modernization slices for root/privilege, services,
  virtualization, and NVIDIA automation.
- [Platform automation ownership](platform-automation-ownership.md) —
  the approved tool boundary, bootstrap order, and platform constraints.
- [Vanilla Plex platform runbook](vanilla-plex-runbook.md) — guarded Phase 1
  path from prepared Proxmox to an exposed vanilla Plex service.
- [Talos vGPU compatibility spike](talos-vgpu-compatibility.md) — protected
  input contract and offline gate for the required host/guest driver proof.
- [Self-supported vGPU architecture](self-supported-vgpu-architecture.md) — Ansible,
  OpenTofu, Talos, and Flux boundaries plus operational checkpoints.
- [Talos vGPU trusted module key](talos-vgpu-trusted-key.md) — protected
  self-signed module-signing key management and Talos trusted-key staging.
- [Platform orchestration](platform-orchestration.md) — staged SSH bootstrap,
  existing-node validation, optional vGPU, and OpenTofu Talos handoff.
- [Storage and zpool migration](storage-zpool-migration.md) — minimal operator
  runbook for moving existing data pools to `pve-836-01` after vGPU/Plex proof.
- [ADR 0001: Proxmox/NetBox integration boundary](adr/0001-proxmox-netbox-integration-boundary.md) —
  Proxmox-direct provisioning with NetBox as inventory/IPAM consumer, not the
  provisioning control plane.

Upstream submodules retain their own documentation and release processes.
