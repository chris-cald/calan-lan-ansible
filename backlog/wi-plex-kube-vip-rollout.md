---
$schema: schemas/plex-work-item.json
id: wi-plex-kube-vip-rollout
title: Apply guarded digest-pinned kube-vip DHCP on the original target
summary: Apply guarded digest-pinned kube-vip DHCP on the original target without expanding approved scope.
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
    - '[[wi-plex-image-publication]]'
    - '[[wi-plex-original-target-revalidation]]'
    - '[[wi-plex-acceptance-contract]]'
  reference:
    - '[[wi-plex-completion]]'
---

# Apply guarded digest-pinned kube-vip DHCP on the original target

## Goal

Prepare the smallest reviewed DHCP-backed kube-vip change, pinned to the verified
repository-plus-digest. After explicit rollout approval, the parent applies only
that change through existing guarded boundaries and verifies the actual runtime.

## Approval gate and delegation

Fresh explicit approval of the rendered diff, digest, original target, blast
radius, private snapshots and rollback limits is required before live apply or
any DHCP request. The recorded `keep-private` decision authorizes authenticated
original-target pull acceptance for the exact digest through the already-declared
dedicated installer pull-only reader; it does not change package visibility,
borrow publisher/source/Flux credentials, or authorize rollout. Existing prospective DHCP scope is not blanket execution
permission. No agent applies, no auto cascade; stop if the preflight is stale.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

Active lease/fault/restart scenarios also require separate parent approval of
bounded disruption, observation window and stop conditions. No router/IPAM or
unapproved lease-setting changes. No tracked kube-vip apply/verifier exists yet:
implement the narrow guarded seam with offline TDD and independent review first,
not a full provisioning-runbook replay.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Use offline TDD for any source/workflow changes; independently review rendered RBAC, scoped guest macvlan/network capabilities, interface ownership and exact digest. Preserve default-disabled apply, typed confirmation, no_log and fail-closed guards.
- [ ] Reconfirm original scope/full health immediately before the parent applies. Record approval and actual native command exits plus pre/post state privately; a launch receipt is not completion.
- [ ] Confirm running pod imageID resolves to the approved Linux/amd64 digest, intended service reconciliation succeeds and no unowned interface or unrelated resource is changed.
- [ ] Preserve VM/NIC/disks/kernel, signature enforcement, machine configuration and taints; no host privilege expansion, generic lease daemon, static-address substitution, router/IPAM writes, tunnels, UPnP or firewall workaround.
- [ ] Document precisely recorded rollback inputs/limits and stop on partial failure without automatic cleanup or reapply. Successful rollout alone is not durable DHCP, Plex or transcode acceptance; complete the real lease criteria below before closing this combined rollout/proof item.

- [ ] Observe real acquisition and Plex-service datapath/address consistency, binding lease identity, service state and deployed image to the same original target in protected evidence.
- [ ] Observe real renewal/rebinding with lease timing and continuing exclusive ownership; do not accept mocks, source inspection or a single acquired lease as runtime proof.
- [ ] Exercise expiry/error and reacquisition safely: stop advertising/using expired ownership, then prove correct changed-address datapath and Service-watch side effects. Do not present an expired lease as reserved.
- [ ] Prove collision avoidance against actual external DHCP/network boundaries within the approved isolation. Reject foreign/pre-existing interface ownership and preserve unrelated interfaces/resources.
- [ ] Prove stable restart identity and owned-interface lifecycle across approved kube-vip restart, without duplicate ownership, lease leakage or stale service/address state; recheck health afterward.
- [ ] Retain timestamps, actual tool exits, failures and all skips. Every required real scenario must pass; missing coverage blocks Flux/Plex acceptance rather than becoming a waiver.

## Relationships

- `part_of`: wi-plex-completion

## Evidence

The prior anonymous GHCR denial is preserved as historical evidence only. It is
not a package-absence conclusion and is not retried under this work item. The
later `keep-private` amendment selects authenticated target pull acceptance for
this exact image, subject to a separate default-disabled native pull and its
private receipt; it is neither public visibility evidence nor a workload proof.

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.
