---
$schema: schemas/plex-work-item.json
id: wi-plex-flux-nvidia-plex-storage
title: Deploy Flux-owned NVIDIA and retained Plex storage workloads
summary: Deploy Flux-owned NVIDIA and retained Plex storage workloads without expanding approved scope.
type: work-item
subtype: task
lifecycle: draft
status: draft
status_reason: awaiting-approval
priority: high
owner: parent-session
tags:
  - hitl
  - plex
  - vgpu
links:
  depends_on:
    - '[[wi-plex-original-target-revalidation]]'
  reference:
    - '[[wi-plex-kube-vip-rollout]]'
    - '[[wi-plex-completion]]'
---

# Deploy Flux-owned NVIDIA and retained Plex storage workloads

## Goal

Deploy the NVIDIA runtime/device-plugin and Plex/storage desired state through
Flux on the approved isolated disposable GitOps branch. Preserve the original
target and owned retained static 10Gi Plex storage; production branches stay
unchanged. Kubernetes resources remain Flux-owned, not an imperative fork.

## Approval gate and delegation

Parent must approve the exact GitOps diff, pinned images, storage bindings and
reconciliation/apply scope before writes or resume. Use repository-scoped read-only
Flux credentials. The previous isolated-branch authority does not waive the new
live gate. No destructive PV/PVC deletion, formatting or data migration.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

## Staged-execution boundary

The proven initial DHCP datapath and owned-node regression permit this item's
scoped Flux/NVIDIA/Plex **staging** after its own exact GitOps approval gate.
They do not complete `wi-plex-kube-vip-rollout`: real renewal/rebinding,
expiry/reacquisition, collision, and restart proof remain unwaived final
acceptance requirements. This staging boundary never turns device-plugin
readiness, Flux reconciliation, or Plex readiness into durable DHCP or final
Plex acceptance.

Current source gaps: generic Plex depends on `metallb-config` and nonexistent
`local-path`; the approved retained static 10Gi PV/PVC overlay is absent, as are
the required node selector/toleration/runtime bindings. Repair these in a narrow
proof-specific overlay with offline TDD, supplied protected topology and no
node-taint change; do not change other clusters or treat missing manifests as
deployed. Verify a fresh rendered diff against the acceptance contract.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Apply offline TDD for source/manifests/workflow behavior, render/validate exact pins and ownership, then independently review before a parent-approved commit/reconciliation.
- [ ] Prove Flux source authentication and reconciliation of the exact isolated revision using separate read-only credentials; production GitOps branches and unrelated workloads stay unchanged.
- [ ] Prove NVIDIA runtime/device-plugin readiness and expected allocatable GPU resource on the unchanged node, with full native health; device-plugin readiness alone is not a Plex allocation.
- [ ] Prove static retained 10Gi PV/PVC ownership, correct binding/mounts and persistence without reclaim/delete/format or replacing existing data. Keep actual paths and topology outside Git.
- [ ] Prove the constrained Plex workload is Flux-managed and reachable through the accepted DHCP-backed service, with private state preserved. Record exact revisions/digests, native exits and rollback limits; no transcode acceptance yet.

## Relationships

- `part_of`: wi-plex-completion

## Evidence

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.
