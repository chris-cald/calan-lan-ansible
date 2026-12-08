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
  depends_on:
    - '[[wi-plex-original-target-revalidation]]'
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
state and protected approval receipts remain outside this checkout. Delegate `plex-acceptance-contract` prepares code/tests in its isolated worktree;
`plex-contract-independent-review` reviews the draft read-only. The parent alone
may adopt a reviewed amendment into the active process after its explicit gate.
Agents do not mutate runtime journals, results or targets.
Inherit the [parent safety contract](wi-plex-completion.md).

## Tasks

- [x] Inventory the actual future evaluator and its required gates read-only.
- [x] Prepare and independently review an offline prospective draft.
- [ ] Obtain precise contract approval and satisfy adoption prerequisites.
- [ ] Validate and independently review it before dependent live work.

## Acceptance Criteria

- [ ] Preserve byte-exact historical inputs, false MetalLB evidence, results, original contract and failed attempts; bind the new prospective contract to the same run without replay mutation.
- [ ] Require exact-source native amd64 validation, verified digest publication/pull, fresh original-target revalidation, guarded rollout and real DHCP acquisition, renewal, expiry/reacquisition, collision and restart proof.
- [ ] Require Flux-owned NVIDIA/Plex retained storage, actual Plex GPU allocation and hardware playback, final guarded idempotence and independent acceptance. No load-balancer label or one-shot lease can satisfy these gates.
- [ ] Use offline red-green tests for any evaluator/workflow change: fail when a required receipt is absent, stale, mismatched, skipped or false; make only the approved contract change and run focused/broader checks. Never weaken full-health, identity, signature or receipt safety guards.
- [ ] Obtain independent read-only review and a normal committed checkpoint where applicable. Record sanitized approval/validation only, with all live acceptance gates still false until actual proof.

## Relationships

- `part_of`: wi-plex-completion

## Evidence

No contract amendment has been executed by creating this item. Private runtime
artifacts are not linked or copied here. Original and amended contract evidence
must remain distinguishable; a process edit is not deployment acceptance.

An offline draft preserves the original dispatch boundary and historical MetalLB
predicate until an explicit new prospective receipt. Independent review found
that its receipt validator accepted any syntactically valid source commit; the
worker corrected it to require the exact approved candidate, with a failing
wrong-source regression first. Initial 116 offline cases passed but did not
cover this defect; those passes are not clearance. Precise contract approval,
actual adapter/native-replay verification, real observation verifier, adoption
and live evidence all remain outstanding.

The corrected draft landed as commit `74679b8` after independent clearance for
**draft landing only**. Parent reran the focused suite successfully; the reviewer
independently confirmed 117 passing tests, the exact source pin and patch hashes.
See the [draft handoff](../tests/fixtures/plex-acceptance/README.md) and
[offline test suite](../tests/test_plex_prospective_acceptance.mjs). The active
process was not changed and no prospective receipt was issued.

## Additive private-pull boundary

For the prospective isolated proof, retain private registry visibility and use
only a later authenticated original-target exact-image pull as registry
acceptance evidence. A delivered pull-only reader with a matching declared
selector is not evidence of its principal or package scope. The observed
registry authorization denial leaves this gate pending owner package-access
confirmation; offline RBAC, image pins, and binding validation do not satisfy
any live DHCP, Flux, Plex, GPU, or final-contract criterion. This additive note
preserves all historical approval and checklist statements unchanged.
