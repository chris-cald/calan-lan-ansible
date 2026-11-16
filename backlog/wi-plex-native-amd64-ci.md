---
$schema: schemas/plex-work-item.json
id: wi-plex-native-amd64-ci
title: Validate and build exact kube-vip source on native amd64
summary: Validate and build exact kube-vip source on native amd64 without expanding approved scope.
owner: plex-native-ci
assignee: plex-native-ci
type: work-item
subtype: task
lifecycle: active
status: running
status_reason: implementation
priority: high
links:
  reference:
    - '[[wi-plex-completion]]'
  evidence:
    - https://github.com/chris-cald/kube-vip/actions/runs/43674026655
    - https://github.com/chris-cald/kube-vip/actions/runs/43934036681
tags:
  - hitl
  - plex
  - vgpu
---

# Validate and build exact kube-vip source on native amd64

## Goal

Run native Linux amd64 GitHub Actions validation and a non-publishing image
build in [chris-cald/kube-vip](https://github.com/chris-cald/kube-vip), using an
isolated branch/workflow that checks out the exact source
[f86d86485743b3ee84626b50511495810c79839e](https://github.com/chris-cald/kube-vip/commit/f86d86485743b3ee84626b50511495810c79839e).
Keep [upstream PR 1860](https://github.com/kube-vip/kube-vip/pull/1860) and its
head unchanged. The workflow revision is separate from the tested source SHA.

## Approval gate and delegation

Fork GitHub Actions validation/build ONLY is approved. No registry publication,
credential expansion, signing identity, upstream PR mutation or target access.
The delegated CI worker prepares/validates the isolated workflow; the parent
coordinates authorized repository writes. Any source fix needs a new decision
because this item validates the exact candidate, not a moving branch.

All work inherits the [parent safety and evidence contract](wi-plex-completion.md).
Delegation describes responsibility, not completed execution or mutation authority.

## Tasks

- [x] Confirm prerequisites and explicit authority with the parent.
- [ ] Execute only the bounded scope above and preserve original evidence.
- [ ] Submit actual results for independent review before any status advancement.

## Acceptance Criteria

- [ ] Prove the runner is native Linux amd64 (not amd64 emulation on ARM), log toolchain/runner versions and exact source checkout, and retain the public run URL and job exits.
- [ ] Use TDD for workflow/source behavior: observe a failing offline contract, make the smallest correction, run focused then relevant broader checks, and review before the authorized Actions execution.
- [ ] Run all 45 real DHCP tests (24 vip, 21 services) plus complete vip, instance and services suites. Preserve every result/skip and give each skip a reason and coverage impact; no continue-on-error or skip additions to hide failures.
- [ ] Re-exercise unchanged upstream TestRecoverEgressAfterEndpointLoss on native amd64. Require no unexplained failure; an environment or upstream classification is not a green test. A remaining failure blocks downstream acceptance pending a separate explicit decision.
- [ ] Build Linux/amd64 from the exact source without push; bind artifact identity/checksum and build inputs to that source and workflow run. Confirm PR 1860 HEAD and DCO remain unchanged. Build success is not publication or live acceptance.

## Relationships

- `part_of`: wi-plex-completion

## Evidence

No completion evidence is asserted by this item. Keep protected runtime evidence
outside the checkout; record only sanitized results and public source/CI links.
Document skips explicitly and preserve partial/failed attempts.

### Delegation and preparation checkpoint

- Delegate `plex-native-ci` prepared a separate-worktree implementation with
  red/green offline tests; parent requested a follow-up correction to avoid
  creating a privileged BuildKit container. Initial work is retained, not erased.
- Parent freshly verified PR 1860 remains open at the exact candidate SHA, then
  created [ci/plex-kube-vip-f86d864](https://github.com/chris-cald/kube-vip/tree/ci/plex-kube-vip-f86d864)
  from that SHA through GitHub MCP. The upstream PR branch was not modified.
- Initially branch creation was the only remote mutation. Subsequently the
  corrected workflow was independently cleared and uploaded as fork-only commit
  [48ec62f01264e54086fe0d69de4f6e459f172b2c](https://github.com/chris-cald/kube-vip/commit/48ec62f01264e54086fe0d69de4f6e459f172b2c).
  [Native Actions run 43674026655](https://github.com/chris-cald/kube-vip/actions/runs/43674026655)
  was confirmed `in_progress` at upload. A launch is not acceptance.
- Independent public-source preflight and publication-plan delegates completed
  their read-only preparation. No target operation or publication occurred.
- Independent CI review found the initial reporter enforced only 42 mandatory
  regressions. The correction adds exactly the three omitted VIP names and six
  missing/skipped negative cases: 24 VIP + 21 services = 45 required passes.
  Parent reran all 8 Python harness tests and 54 Ruby assertions successfully.
  The namespace-dependent identity test remains a separately reported gap.
- No privileged BuildKit container is created; the harness explicitly checks
  the existing hosted Docker daemon's default driver. Build artifacts are
  Docker-save archives with separately verified config/layer identities, not
  registry digests. Actual CA package/bundle provenance remains a publication
  prerequisite. Native run results, artifact acceptance and DCO recheck remain
  pending until the completed run is examined.

### First native attempt: preflight failure

Run `43674026655` completed with failure in **Verify native disposable runner
and source**. The accounting step also failed because no package results existed;
compilation, package execution and image build were skipped. Evidence upload
succeeded. This run establishes neither native test passes nor an image artifact.

The failed attempt is preserved. Delegate `plex-native-ci` completed public-only
diagnosis without establishing a root cause: annotations expose only exit codes
1 and 125; job/run log retrieval returns HTTP 403 and artifact download returns
HTTP 401. Uploaded workflow/driver-check contents exactly match reviewed local
files, and offline tests remain green. No speculative repair/retry occurred.

The item is paused on authenticated evidence access. The parent needs the failed
preflight step log and `preflight.log` from artifact `14145516276`, through an
approved Actions read tool or a sanitized operator-provided copy. Do not share
credentials or extract existing tokens. No source/test/build acceptance is
claimed, and all downstream publication/deployment gates remain blocked.

### Actions-read configuration decision

The operator selected `enable_actions_reads`: configure the existing GitHub MCP
connection for authenticated log/artifact retrieval using existing credentials,
without new tokens or publication/deployment authority. The documented narrow
addition is `X-MCP-Toolsets: default` plus
`X-MCP-Tools: actions_list,actions_get,get_job_logs`, preserving any existing
custom selections and authentication.

Oppi's supported config PATCH cannot update headers. A credential-free exact
text edit was attempted only against a minimal URL-only GitHub entry; it did not
match, so nothing was changed. The parent did not inspect credential-bearing
configuration, extract tokens, replace the entire server entry, or restart the
server. A protected owner-side header merge and session reload (or a suitable
credential-safe configuration tool) was required before evidence retrieval.

### Header update verified; evidence access restored

On the operator's request to review the updated headers, live tool discovery
confirmed `actions_get`, `actions_list` and `get_job_logs` are available, while
`actions_run_trigger` is absent and existing repository tools remain available.
Authenticated `get_job_logs` retrieval for job `132690101334` succeeded. This
verifies the effective read-tool configuration without reading configuration or
credential stores; no additional header edit or sign-in was needed.

The actual preflight log identifies `docker buildx inspect default --format`
as incompatible with the hosted Buildx CLI: `unknown flag: --format`, followed
by `Usage: docker buildx inspect [NAME]` and exit 125. The previous evidence-access
blocker is resolved, but the CI attempt still failed before tests/build.

Delegate `plex-native-ci` is preparing a minimal, test-first read-only driver
inspection compatibility fix. Default socket/context and exact `docker` driver
checks, source pin, 45 required regressions and all privilege restrictions remain
mandatory. The failed attempt is retained; no blind rerun or runner upgrade is
authorized by this correction.

### Reviewed compatibility correction and native retry

The compatibility fix was independently cleared as local commit
`0a4ee220754b774856d736109ce075a3447de199`. The parent reran all eight Python
harness tests, 54 Ruby assertions, Bash syntax, ShellCheck and diff checks:
all passed. Nine fake-CLI cases enforce exactly one valid driver field and
preserve failures for missing/duplicate/other/extra values or a failed command.
These offline tests do not establish native runtime acceptance.

The parent verified the isolated remote branch had not drifted and PR 1860
remained at the exact approved source. Only the three reviewed harness/documentation
files were pushed as fork commit
[e53829a1dc3629c6321c3029fddaa295d3c5a77a](https://github.com/chris-cald/kube-vip/commit/e53829a1dc3629c6321c3029fddaa295d3c5a77a).
The push triggered [native run 43934036681](https://github.com/chris-cald/kube-vip/actions/runs/43934036681),
confirmed in progress. The failed original run remains intact. No image
publication, target operation or workload deployment occurred.

The retry's job `133533756187` subsequently passed **Verify native disposable
runner and source** and exact Go installation. Native package compilation is
in progress; package test results and image acceptance remain pending. The
previous header-access and Buildx preflight blockers are now resolved.
