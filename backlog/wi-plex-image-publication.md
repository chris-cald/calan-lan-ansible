---
$schema: schemas/plex-work-item.json
id: wi-plex-image-publication
title: Approve and publish the verified kube-vip image by digest
summary: Approve and publish the verified kube-vip image by digest without expanding approved scope.
owner: plex-artifact-publication-plan
type: work-item
subtype: task
lifecycle: active
status: paused
status_reason: blocked
priority: high
links:
  depends_on:
    - '[[wi-plex-native-amd64-ci]]'
  reference:
    - '[[wi-plex-completion]]'
tags:
  - hitl
  - plex
  - vgpu
---

# Approve and publish the verified kube-vip image by digest

## Goal

Prepare a minimal publication and pull-verification plan for the exact CI-validated
candidate. Under the conditional `public_publish_pull` decision below, the parent
publishes only the verified artifact and proves an anonymous digest-pinned pull
on the original target. Validation and image identity must pass first.

## Approval gate and delegation

Planning is read-only and delegated; the parent remains the sole mutation writer.
The user selected `public_publish_pull` via the parent's ask interaction:

- After native validation and image-identity gates pass, publish the patched
  `ghcr.io/chris-cald/kube-vip` artifact under its source-SHA image tag, bound to
  `f86d86485743b3ee84626b50511495810c79839e`.
- Make THIS package public; no other package visibility changes are authorized.
- Prove an anonymous repository-plus-digest pull on the original protected target
  only, using the approved original bindings. Do not deploy a workload to prove
  the pull or accept a controller-only pull as original-target evidence.
- No `latest`, upstream publication, Git release tag, new target, credentials or
  signing identities. Do not expand permissions or silently borrow another
  workflow's publisher authority; stop if existing approved authority is
  insufficient.
- No live workload apply. It still requires a separate later typed gate.

This supersedes the earlier publication/visibility/pull approval-pending state,
not the validation prerequisite. Publication is paused pending prerequisite
proof; this decision is not an execution or image-identity receipt.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

Prefer promotion of the exact verified OCI artifact via Actions `GITHUB_TOKEN`
within existing approved minimal package authority; never create a Git release
tag, because all tag pushes trigger upstream publish/latest. The source-SHA tag
above is a container-image tag, not a Git tag. The new decision explicitly covers
publication, this package's visibility and original-target anonymous pull;
existing repair authority alone did not cover them. Live apply remains separate.

## Tasks

- [ ] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Independently check the native CI evidence, exact source SHA, workflow revision, build inputs and artifact checksum; no unverified rebuild or mutable-tag substitution.
- [ ] Bind the recorded `public_publish_pull` decision to passed validation/image-identity evidence and existing minimal publisher permissions outside Git. The parent alone publishes the approved source-SHA image tag and changes only this package to public; preserve actual write/readback receipts.
- [ ] Capture actual registry publication result, repository-plus-sha256 digest, Linux/amd64 manifest and source provenance. If a rebuild is required, rebind and validate its inputs/output rather than claiming byte identity.
- [ ] Independently verify THIS package's public visibility, then prove an anonymous exact-digest pull on the original target and verify manifest/platform/content. Bind fresh original-target identity before the bounded pull without new credentials, targets or workload apply; preserve denied/mismatched attempts. Controller pulls or a pre-existing cached image alone do not prove this gate.
- [ ] Prove the published artifact is the accepted rebase candidate, not the old local 0bbc image. No rebase image is currently published; this criterion remains unchecked until real publication/pull evidence exists.

## Relationships

- `part_of`: wi-plex-completion

## Read-only publication preparation

Delegate `plex-artifact-publication-plan` checked GitHub's primary package
visibility documentation. Making a package public is **irreversible and applies
to every version in that package**, not merely the candidate tag. Inspect any
existing versions before applying the recorded package-wide approval; stop on
unexpected scope. No package existence or current visibility is assumed.

The documented visibility operation requires a package-admin web UI action:
account Packages → kube-vip → Package settings → Change visibility → Public.
There is no documented REST/GraphQL visibility mutation, and the exposed GitHub
MCP toolset cannot perform this setting change. Do not invent an endpoint,
extract a token, or broaden credentials. If the package is private after the
validated publication, the owner must perform this approved step before
anonymous pull proof can proceed.

The current build draft uses Docker-save artifacts from the hosted daemon's
default builder, not a complete OCI layout. Do not assert digest-preserving OCI
promotion or equate its archive checksum/config ID with a registry digest.
Publication design must verify the actual resulting registry manifest and source
binding before any target consumption. No publication has occurred.

References: [GitHub visibility rules](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility#configuring-visibility-of-packages-for-your-personal-account),
[Packages REST reference](https://docs.github.com/en/rest/packages/packages).

## Evidence

The `public_publish_pull` choice is recorded above as a sanitized decision receipt
and in the parent item; publication, visibility readback and target pull remain
unexecuted by this documentation session. No completion evidence is asserted.
Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.

## Additive private-registry amendment

A later protected rollout amendment supersedes the prospective public-visibility
path for the isolated proof artifact: visibility remains private and acceptance
requires an authenticated, exact-image pull on the original target. This note
adds no publication or pull authority and does not alter the historical
anonymous/public denial, approval, or checklist above. The supplied pull-only
reader was delivered without reboot and its declared selector matched metadata;
that is not proof of the credential principal, scope, or package access. The
actual application pull was denied at registry authorization, so live acceptance
remains pending owner confirmation of package-read access.
