---
$schema: schemas/plex-work-item.json
id: wi-plex-idempotence-acceptance
title: Prove guarded idempotence and obtain independent end-to-end acceptance
summary: Prove guarded idempotence and obtain independent end-to-end acceptance without expanding approved scope.
type: work-item
subtype: task
lifecycle: draft
status: draft
status_reason: awaiting-approval
priority: high
owner: independent-readonly-reviewer
tags:
  - hitl
  - plex
  - vgpu
links:
  reference:
    - '[[wi-plex-completion]]'
---

# Prove guarded idempotence and obtain independent end-to-end acceptance

## Goal

After all real runtime gates pass, the parent performs the approved idempotence
check and an independent read-only reviewer audits the complete same-target
chain. Keep the original run and historical failed evidence intact.

## Approval gate and delegation

Parent separately approves any convergence/reconciliation that can mutate, even
if expected to be a no-op. Reviewer is never the target mutation writer. No reset,
reinstall, re-provision, state refresh, cleanup, replay of completed workers or
host privilege expansion to manufacture green evidence.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Run the documented original-target check/dry-run first, then only the explicitly approved guarded no-op/convergence operation; collect actual exits and zero unintended change evidence for Flux, networking, GPU and storage.
- [ ] Prove unchanged original VM/NIC/disks/controller lineage, exact pins, retained data, durable DHCP ownership and full native health; preserve private pre/post state and distinguish intended computed output from real drift without weakening guards.
- [ ] Independently audit native amd64 CI and image provenance/pulls, original-target revalidation, guarded rollout, all five real lease scenarios, Flux/storage ownership, actual Plex GPU allocation and hardware playback.
- [ ] Catalog every skip, environment limitation, failure and counterevidence with impact. No unexplained failure or unperformed required runtime scenario may be labeled all-green; escalate unresolved decisions to the parent.
- [ ] Record independent acceptance with actual verifier exits and sanitized conclusions bound to run 01M5WJP6RNWRE7V9GE3F59WCG2. Only then transition satisfied children through supported DV lifecycle; parent completion and legacy spike closure remain separately reviewed decisions.

## Relationships

- `part_of`: [[wi-plex-completion]]
- `depends_on`: [[wi-plex-gpu-hardware-playback]]
- `depends_on`: [[wi-plex-kube-vip-rollout]]

## Evidence

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.
