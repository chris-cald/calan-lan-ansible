---
$schema: schemas/plex-work-item.json
id: wi-plex-original-target-revalidation
title: Revalidate the unchanged original target and deployment prerequisites
summary: Revalidate the unchanged original target and deployment prerequisites without expanding approved scope.
type: work-item
subtype: task
lifecycle: draft
status: draft
status_reason: awaiting-approval
priority: high
owner: plex-deployment-preflight-plan
tags:
  - hitl
  - plex
  - vgpu
links:
  depends_on:
    - '[[wi-plex-image-publication]]'
  reference:
    - '[[wi-plex-completion]]'
---

# Revalidate the unchanged original target and deployment prerequisites

## Goal

Prepare and then collect fresh read-only evidence for the original protected
target only, before any downstream live change. No inference from inventory
labels, stale endpoints or previous health receipts.

## Approval gate and delegation

The preflight planner and all delegated agents remain read-only against targets.
Parent controls any later mutation. Resolve missing protected inputs through the
parent; stop on ambiguity or drift. This item grants no repair, apply or reboot.
The CI approval does not grant target credentials or new access.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

Do not rerun `vgpu-e2e-runbook.sh`, including collect-inputs: it can select another
host, and no resume-only path exists. The public `provision.py --apply
--verify-installed-disk-boot` combination is a read-only probe only with the
approved original protected bindings; the flag name is not general apply
authority. Reuse no ambient or newly selected target.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Bind fresh strict-known-host and original-NIC QEMU-agent discovery to the original VM, disks, NIC, cluster/controller identity and protected lineage; successful NetBox discovery must precede the approved original-target fallback.
- [ ] Use the existing explicit private regular nonsymlink single-file kubeconfig and native authenticated clients, with no ambient fallback or replacement credentials.
- [ ] Revalidate exact disk-only boot, approved kernel and effective module-signature enforcement, accepted mdev mapping/profile/capacity, final-toolkit extensions, actual NVIDIA driver and strict full native health. Do not repeat completed upgrades or attachments to manufacture evidence.
- [ ] Confirm digest access, scoped guest networking feasibility, available GPU resources, Flux branch/read-only credential boundaries and ownership of retained static 10Gi Plex storage without changing them.
- [ ] Produce a sanitized preflight verdict and protected pre-state bindings, separate stale/history evidence from fresh proof, and stop on drift. No destructive reset, reinstall, provisioning, controller refresh, host privilege expansion, Talos configuration or taint changes.

## Relationships

- `part_of`: wi-plex-completion

## Evidence

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.
