---
$schema: schemas/plex-work-item.json
id: wi-plex-acceptance-contract
title: Amend the prospective acceptance contract to kube-vip DHCP
summary: Replace only the future MetalLB gate without rewriting historical evidence.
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
  reference:
    - '[[wi-plex-completion]]'
---

# Amend the prospective acceptance contract to kube-vip DHCP

## Goal

The existing process final required gate still names `metallb`. Amend the
prospective acceptance contract for run `01M5WJP6RNWRE7V9GE3F59WCG2` to the
approved kube-vip DHCP proof before live rollout. Do not modify historical
process/task inputs or results during replay, or manufacture success by renaming
a false flag.

## Approval gate and delegation

The parent must record approval of the precise prospective contract amendment
and preserve the original contract and evidence. The prior DHCP scope decision
supports the proposal, not an unreviewed process rewrite. Process/controller
state and protected approval receipts remain outside this checkout. Agents may
review sanitized contracts read-only; the parent is the sole mutation writer.
Inherit the [parent safety contract](wi-plex-completion.md).

## Tasks

- [ ] Inventory the actual future evaluator and its required gates read-only.
- [ ] Prepare the smallest prospective change and obtain parent approval.
- [ ] Validate and independently review it before dependent live work.

## Acceptance Criteria

- [ ] Preserve byte-exact historical inputs, false MetalLB evidence, results, original contract and failed attempts; bind the new prospective contract to the same run without replay mutation.
- [ ] Require exact-source native amd64 validation, verified digest publication/pull, fresh original-target revalidation, guarded rollout and real DHCP acquisition, renewal, expiry/reacquisition, collision and restart proof.
- [ ] Require Flux-owned NVIDIA/Plex retained storage, actual Plex GPU allocation and hardware playback, final guarded idempotence and independent acceptance. No load-balancer label or one-shot lease can satisfy these gates.
- [ ] Use offline red-green tests for any evaluator/workflow change: fail when a required receipt is absent, stale, mismatched, skipped or false; make only the approved contract change and run focused/broader checks. Never weaken full-health, identity, signature or receipt safety guards.
- [ ] Obtain independent read-only review and a normal committed checkpoint where applicable. Record sanitized approval/validation only, with all live acceptance gates still false until actual proof.

## Relationships

- `part_of`: [[wi-plex-completion]]
- `depends_on`: [[wi-plex-original-target-revalidation]]

## Evidence

No contract amendment has been executed by creating this item. Private runtime
artifacts are not linked or copied here. Original and amended contract evidence
must remain distinguishable; a process edit is not deployment acceptance.
