---
$schema: schemas/plex-work-item.json
id: wi-plex-image-publication
title: Approve and publish the verified kube-vip image by digest
summary: Approve and publish the verified kube-vip image by digest without expanding approved scope.
type: work-item
subtype: task
lifecycle: draft
status: draft
status_reason: awaiting-approval
priority: high
owner: plex-artifact-publication-plan
tags:
  - hitl
  - plex
  - vgpu
links:
  reference:
    - '[[wi-plex-completion]]'
---

# Approve and publish the verified kube-vip image by digest

## Goal

Prepare a minimal publication and pull-verification plan for the exact CI-validated
candidate. After separate explicit approval, the parent publishes only the
approved artifact to the approved repository and verifies immutable digest pulls.

## Approval gate and delegation

Planning is read-only and delegated; publication is NOT approved. Parent must
obtain approval for destination, visibility, scoped publisher authority and exact
artifact before any registry write. Do not create credentials/signing identities
or silently reuse another workflow's publisher authority. No live rollout here.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

Prefer promotion of the exact verified OCI artifact via Actions `GITHUB_TOKEN`
with separately approved minimal package authority; never create a Git release
tag, because all tag pushes trigger upstream publish/latest. Publication,
visibility, intended-identity digest pull and live apply require distinct
confirmations; existing repair authority excludes them.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Independently check the native CI evidence, exact source SHA, workflow revision, build inputs and artifact checksum; no unverified rebuild or mutable-tag substitution.
- [ ] Record explicit publication approval and minimal permissions outside Git; keep only a sanitized approval outcome here. Publication is performed by the parent sole mutation writer.
- [ ] Capture actual registry publication result, repository-plus-sha256 digest, Linux/amd64 manifest and source provenance. If a rebuild is required, rebind and validate its inputs/output rather than claiming byte identity.
- [ ] Independently pull the exact digest with the intended scoped read-only access and verify manifest/platform/content; preserve denied or mismatched attempts. Resolve private runtime access through protected intake only.
- [ ] Prove the published artifact is the accepted rebase candidate, not the old local 0bbc image. No rebase image is currently published; this criterion remains unchecked until real publication/pull evidence exists.

## Relationships

- `part_of`: [[wi-plex-completion]]
- `depends_on`: [[wi-plex-native-amd64-ci]]

## Evidence

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.
