---
$schema: schemas/plex-work-item.json
id: wi-plex-completion
title: Complete the original-target vGPU Plex proof with independent acceptance
summary: Coordinate eight gated remaining-work items without rewriting spike history.
type: work-item
subtype: epic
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
    - '[[wi-plex-idempotence-acceptance]]'
  reference:
    - '[[wi-vgpu-talos-compatibility-spike]]'
    - '[[wi-plex-acceptance-contract]]'
    - '[[wi-plex-flux-nvidia-plex-storage]]'
    - '[[wi-plex-gpu-hardware-playback]]'
    - '[[wi-plex-idempotence-acceptance]]'
    - '[[wi-plex-image-publication]]'
    - '[[wi-plex-kube-vip-rollout]]'
    - '[[wi-plex-native-amd64-ci]]'
    - '[[wi-plex-original-target-revalidation]]'
---

# Complete the original-target vGPU Plex proof

## Goal

Coordinate the remaining work from the [existing compatibility spike](wi-vgpu-talos-compatibility-spike.md)
through real original-target acceptance. This graph is not a new deployment,
authority grant, spike closure, or evidence reset. The run remains
`01M5WJP6RNWRE7V9GE3F59WCG2`.

## Current checkpoint

These are supplied checkpoint facts, not new verification performed by this
documentation task:

- [PR 1860](https://github.com/kube-vip/kube-vip/pull/1860) remains open at exact
  HEAD [f86d86485743b3ee84626b50511495810c79839e](https://github.com/chris-cald/kube-vip/commit/f86d86485743b3ee84626b50511495810c79839e);
  DCO is green. Keep that PR unchanged; CI uses a separate fork branch/workflow.
- 45 real local Linux amd64 DHCP tests pass: 24 vip and 21 services. Complete
  vip and instance packages exit zero with namespace skips documented.
- Services has 116 top-level PASS and one FAIL: unchanged upstream
  `TestRecoverEgressAfterEndpointLoss` fails reexec with `invalid argument`
  under the amd64-on-ARM VM. Native ARM diagnostic skips on `EPERM`.
  This is **not all-green**, nor native amd64 clearance.
- Authenticated bootstrap health and exact installed-disk cold boot, separate
  read-only mdev reconciliation and final-toolkit full health are reported
  proven. Preserve the original failed attachment outcome and all historical
  failures; freshly revalidate the same target before downstream changes.
- No rebase image is published; old local image `0bbc` is an invalid replacement.
  No kube-vip DHCP deployment or Plex deployment is accepted. No real GPU-backed
  Plex playback or final end-to-end idempotence is accepted.
- At graph creation, fork GitHub Actions validation/build ONLY was approved;
  publication, visibility, intended-identity pulls and live apply were pending.
  The later `public_publish_pull` decision below authorizes only the conditional
  publication/public-visibility/original-target anonymous pull slice. Live apply
  remains behind its separate typed gate.

## Decision receipt: public_publish_pull

The parent reports the user's explicit ask selection `public_publish_pull`.
After validation and image-identity gates pass, the parent may publish the patched
`ghcr.io/chris-cald/kube-vip` source-SHA image tag for
`f86d86485743b3ee84626b50511495810c79839e`, make THIS package public and perform
original-target anonymous digest-pinned pull proof. No `latest`, upstream
publication, Git release tag, new credentials, new signing identity or new target
is authorized. Existing approved authority only; stop if it is insufficient.
No live workload apply is authorized: a separate later typed gate is mandatory.

This is a sanitized decision receipt, not CI, image-identity, registry, pull or
deployment evidence. The [publication item](wi-plex-image-publication.md) remains
blocked by native validation/image identity and records the exact acceptance
boundaries. Its DV state is `paused` / `blocked`, not completed or dispatch-ready.
All other item states and execution dependencies remain unchanged. Fresh
original-target identity is mandatory before the approved anonymous pull;
the downstream revalidation item still gates deployment. No private approval
artifact, credential or target binding is linked here.

## Tasks and dependency graph

The table is a navigation summary; authored frontmatter `links.depends_on`
edges are authoritative for execution. Child body `part_of` edges are containment,
not execution dependencies, so they do not create a cycle with this completion
item's final acceptance dependency.

| Item | Prerequisite | Responsible delegate / boundary |
| --- | --- | --- |
| [wi-plex-native-amd64-ci](wi-plex-native-amd64-ci.md) | None; exact-source CI authority only | `plex-native-ci`: native validation and non-publishing build |
| [wi-plex-image-publication](wi-plex-image-publication.md) | Native amd64 CI | `plex-artifact-publication-plan`: read-only plan; parent publishes only after approval |
| [wi-plex-original-target-revalidation](wi-plex-original-target-revalidation.md) | Verified publication/pull | `plex-deployment-preflight-plan`: read-only original-target preflight |
| [wi-plex-acceptance-contract](wi-plex-acceptance-contract.md) | Original-target revalidation | `plex-acceptance-contract`: isolated draft; `plex-contract-independent-review`: review; parent-only adoption |
| [wi-plex-kube-vip-rollout](wi-plex-kube-vip-rollout.md) | Publication, original target, contract amendment | Parent only: guarded rollout plus all real DHCP lease scenarios |
| [wi-plex-flux-nvidia-plex-storage](wi-plex-flux-nvidia-plex-storage.md) | DHCP rollout/proof and original target | Parent only: approved isolated Flux change/reconciliation |
| [wi-plex-gpu-hardware-playback](wi-plex-gpu-hardware-playback.md) | Flux/NVIDIA/Plex/storage | Parent only: actual allocation and hardware playback |
| [wi-plex-idempotence-acceptance](wi-plex-idempotence-acceptance.md) | Hardware playback and durable DHCP | Parent no-op proof; independent read-only acceptance reviewer |

Planning and public-source review can proceed in parallel. Dependency completion
is required before execution/acceptance, not before read-only drafting. Assignment
names identify delegated responsibilities, not successful worker completion.

## Safety, authority and evidence contract

- **No auto cascade.** Every item is tagged `hitl`, including authorized CI;
  `ready` means parent-dispatchable, not AFK permission. The parent explicitly
  advances each stage only after prerequisites, fresh evidence and required
  decisions. Never select a downstream item merely because a worker exited.
- **Original target only; parent sole mutation writer.** Agents are read-only
  against targets. Never rerun the full `vgpu-e2e-runbook.sh`, even collect-inputs,
  because it can select another host and has no resume-only path. Missing inputs
  or ambiguous identity must stop, not be inferred.
- **Protected material stays outside Git.** No topology, endpoint addresses,
  credentials, claims, license material, private paths, inventories, signing keys,
  client configurations, controller state or private runtime artifact links.
  Use protected caller-supplied bindings; record only sanitized outcomes and
  public source/PR/CI references here.
- **Preserve guards and history.** Default-disabled apply, typed confirmations,
  private prompts, `no_log`, input validation, full native health, signature
  enforcement and fail-closed receipt/rollback checks remain mandatory. Preserve
  partial effects and failed receipts; no rollback claim without recorded state.
- **No destructive recovery or privilege expansion.** No reset, reinstall,
  provisioning, disk replacement, state refresh, host capability expansion,
  machine-configuration/taint change, unapproved helper daemon or router/IPAM
  write. Scoped guest networking requires reviewed explicit authority.
- **Source/workflow behavior uses TDD.** Small failing offline regression, minimum
  fix, focused then broader green, independent review and normal commit before
  any separately guarded live validation. This graph is documentation only and
  uses the TDD exemption: schemas, links, lifecycle and graph validation instead.
- **Real evidence closes work.** Bind source/revision/digest, exact target and run,
  timestamps, actual native exits and independent outcomes. Preserve and classify
  every failure/skip; skipped required live proof stays blocked. CI launch,
  mocks, green DCO, static review, pod readiness and GPU smoke cannot substitute
  for runtime proof. Keep sanitized acceptance records separate from private data.
- **Explicit publication boundaries.** Prefer promoting the exact verified OCI
  artifact using approved Actions `GITHUB_TOKEN` permissions. Never create a Git
  release tag: all tag pushes trigger upstream publication/latest. No credential,
  visibility or signing-identity expansion by implication from repair authority.

## Acceptance Criteria

- [ ] All eight child items have their real acceptance evidence independently reviewed; no required gate is waived, merely renamed or falsely marked done.
- [ ] Every approval boundary is recorded, original identity/data and protected inputs remain preserved, and all skips/failures have truthful coverage classifications.
- [ ] Independent final acceptance binds the entire chain to the unchanged original target and same run, including real hardware playback and guarded idempotence.
- [ ] The parent records a sanitized closure decision using supported DV lifecycle only after evidence exists. This epic does not automatically close the broader compatibility spike or authorize production rollout.

## Relationships

Execution dependencies are declared in frontmatter `links.depends_on`.

## DV operation and validation

Use the installed CLI without installing dependencies or changing global config:

```sh
DV=/Users/macos/dev/org/calan-co/doc-vader/dist/cli/doc-vader.js
node "$DV" work list --json
node "$DV" work show wi-plex-completion --json
node "$DV" work graph export --format json
node "$DV" work-management lint-frontmatter --strict backlog/wi-plex-*.md backlog/wi-vgpu-talos-compatibility-spike.md
node "$DV" backlog validate --format json --fail-on warning
```

The [Plex metadata schema](../schemas/plex-work-item.json) permits descriptive
`wi-plex-*` IDs, requires human gating, and uses the bundled DV lifecycle/reason
vocabulary. Stock canonical metadata otherwise restricts `wi-` IDs to numbers.
The [legacy spike schema](../schemas/vgpu-spike-legacy.json) routes only the
existing spike, retaining `in-progress` and all historical text. No repository
migration, global configuration or automatic completion is introduced; `dv.yaml`
remains unchanged. Legacy spike closure needs its own reviewed schema/lifecycle
decision rather than silently rewriting history.

Future transitions use `work-item transition --id ID --status STATUS --reason
REASON --dry-run` first, then the same command without `--dry-run` only when
factual evidence and parent authority justify it. Use `work-item link evidence`
for sanitized evidence, not private runtime paths. Every downstream draft stays
unexecuted until its explicit decision; dependency edges alone do not grant
permission. Use canonical `## Acceptance Criteria` checklists for closure gates.

Baseline limitations: root README.md and CONTRIBUTING.md are absent in this
checkout despite the repository entrypoint instructions. Repository-wide
`validate` reports pre-existing missing frontmatter/type on docs and its bundled
backlog subcommand says not implemented; use the actual `backlog validate`
command above. That aggregate command exits zero despite those diagnostics;
its output is byte-identical before and after this change. Do not migrate
unrelated docs to hide these errors.

### Initial graph documentation validation checkpoint

- `work-management lint-frontmatter --strict`: all 10 backlog files pass.
- `backlog validate --format json --fail-on warning`: exit zero; 10 files,
  zero duplicate IDs, unresolved wikilinks, parse errors, missing inbound
  references, schema violations or schema-load errors.
- `work list --json`: all 10 work items visible; `work show --json` succeeds
  for all nine new IDs with unchecked acceptance criteria and expected status.
- `work graph export`: 10 work items plus 10 scopes; exact 12 dependency edges
  independently checked acyclic; eight parent-containment edges. The only
  diagnostics are the 15 pre-existing docs files without IDs.
- `work ready --json`: zero candidates; every new item excluded by HITL.
- Relative link check: all 57 new/additive Markdown and wiki references resolve.
  The original spike is preserved byte-for-byte after removing only its two
  routing fields and additive graph section; `dv.yaml` is unchanged.
- Supported lifecycle exercised: CI `draft` to `ready`/`scheduled`, first with
  `--dry-run`, then actual metadata transition. No item marked completed.
- `git diff --check`: passes. No deployment, remote command, dependency install,
  global config change, or private runtime evidence inspection was performed.

### Execution-state validation correction

After the parent landed the graph and transitioned only CI to `running`, strict
lint failed: the installed DV body extractor treated the first `part_of`
wikilink as a dependency while omitting later body dependency lines. The failure
was reproduced independently in an isolated fixture, not bypassed by changing
item states or disabling validation.

The supported representation now puts all 12 execution edges in frontmatter
`links.depends_on` and keeps eight body `part_of` edges as plain IDs. Graph
projection retains the same semantics. Strict frontmatter and backlog validation
pass with CI truthfully running and downstream items gated. Negative fixtures
confirmed publication/rollout still reject unsatisfied prerequisites. DV source
and global configuration were not changed; its parser defect remains upstream
work rather than a hidden local tool patch.

## Additive private proof checkpoint

A protected rollout amendment prepares an isolated private-proof path only. The
offline Flux RBAC and controller image pin packet, plus native protected-binding
validation, are review inputs and are not a live installation or hardware
acceptance. The supplied pull-only registry reader was delivered without reboot
and matched its declared selector, but this does not establish its principal or
scope. The exact private application pull remains authorization-denied; pending
owner package-access confirmation, no retry, reconciliation, DHCP, Flux, Plex,
or acceptance action is authorized. This does not revise historical anonymous
or public decision records above.
