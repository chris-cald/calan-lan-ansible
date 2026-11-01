---
id: wi-vgpu-talos-compatibility-spike
title: Prove Talos vGPU compatibility before platform rollout
status: in-progress
subtype: spike
priority: high
---

# Talos vGPU compatibility spike

## Goal

Prove or reject the exact Proxmox NVIDIA vGPU Manager, Talos kernel, and
NVIDIA guest-driver combination required to share the two physical GPUs among
AI and video workloads.

## Constraints

- Proxmox host changes remain guarded, operator-run Ansible work.
- Talos nodes stay immutable: no SSH or package installation inside guests.
- Do not place inventory, topology, credentials, license material, private
  keys, or controller state in Git.
- Do not test against production workloads or the only shared GPU capacity
  without an approved maintenance window and rollback plan.

## Acceptance criteria

- [ ] Record the exact GPU model, supported vGPU profile, Proxmox release,
  NVIDIA vGPU Manager branch, Talos release/kernel, and guest-driver branch.
- [ ] Confirm NVIDIA licensing and distribution terms permit the required
  custom Talos system-extension build.
- [ ] Build a reproducible, version-pinned guest-driver extension compatible
  with the selected Talos kernel and host vGPU Manager.
- [ ] In a disposable VM, prove the mediated device is visible after Talos
  boot and the extension loads without SSH or package installation.
- [ ] Through Flux, deploy the NVIDIA runtime/device plugin and verify a
  constrained test workload receives the expected GPU resource.
- [ ] Document upgrade order, rollback limit, and compatibility checks for
  host manager, Talos, guest extension, and Flux workload changes.

## Non-goals

- Changing a production Proxmox host, Talos node, or workload.
- Selecting GPU profile sizes or service scheduling policy.
- Replacing guarded host Ansible with image builds.

## Active disposable Plex proof

- User-approved scope: exactly one protected Proxmox host and one disposable VM;
  this session is the sole mutation writer. Other sessions remain read-only.
- Preserve unrelated workspace files. Never record protected inputs, topology,
  identities, or controller state here.
- Regression seams: provisioning CLI and bounded safe-sudo interfaces, confirmed
  by the operator. Each behavioral fix requires red-green validation, relevant
  broader checks, a new commit, and guarded live validation.
- Do not advance past failed gates: baseline platform, custom kernel, custom
  kernel plus vGPU extension, authenticated install, authenticated cold disk
  reboot, mdev, Flux, MetalLB, Plex reachability, GPU allocation, actual NVIDIA
  hardware transcoding, then final guarded idempotence.
- Registry access is resolved: the dedicated expiring token grants exactly
  `read:packages` and can read all three required immutable artifact digests.
  The credential and its native Talos auth document remain outside the checkout.
  No builder credential was copied and no artifact visibility was changed.
  Authenticated installed-disk Talos, complete bootstrap native health and exact
  authenticated disk-only cold boot are now proven. Mdev/final toolkit and all
  GPU/GitOps/Plex gates remain unaccepted.
- Follow-up Babysitter run: `01M5WJP6RNWRE7V9GE3F59WCG2`. Evidence remains
  outside the checkout; the work item stays active until every real gate passes.

### Historical diagnosis

- Initial reproduction: authenticated API fails twice with unknown TLS authority, while
  maintenance mode is ready. Runtime is the stock installer and the target disk
  has no discovered partitions. Installed custom-kernel boot is not yet proven.
- Confirmed diagnostic defect: bidirectional socat exits on non-interactive
  stdin EOF before delayed boot output. A real-socket offline regression first
  failed, then passed with receive-only capture and QM status isolated to stderr.
- Approved blast radius: retain the same fixed safe-sudo serial capabilities;
  install the committed dispatcher on the selected host only after guarded
  check, then capture only the disposable VM. No host reboot or GPU change.
- Guarded dispatcher check and apply passed with only the dispatcher changed;
  the post-deployment check reports zero changes. Live capture now contains
  firmware and Linux boot bytes. Firmware reports disk boot `Not Found`, then
  starts the attached stock maintenance ISO. This is not custom-kernel proof.
- The exact installer exists as Linux/amd64 through controller-only registry
  access, but anonymous pulls are denied. Generated Talos configuration has no
  registry authentication. Its native `UnattendedInstallConfig` selects the
  intended SCSI disk; offline validation and maintenance dry-run pass.
- Sanitized run evidence: `baseline-boot.json`, `installer-controller-access.json`,
  `serial-red.txt`, `serial-green.txt`, `broader-relevant-green.txt`,
  `safe-sudo-check.json`, `safe-sudo-apply.json`, and `safe-sudo-no-drift.json`.
  Commit receipts remain linked from the run rather than duplicated here.
- Custom-kernel/extension boot, authenticated install/cold disk boot, mdev,
  Flux, MetalLB, Plex reachability, GPU allocation, real hardware transcoding,
  and full-workflow idempotence remain blocked and must not be marked passed.
- Input transport defect: masked terminal intake included bracketed-paste
  control framing. Removing only that exact envelope recovered the unchanged
  credential; the provider then accepted it. Credential values were not logged.
- Registry-auth provisioning support passed offline regression/broader checks
  and independent review, and is committed before live validation.
- New artifact root cause: the installer UKI's actual kernel matches the recorded
  kernel image, but its sole embedded trusted certificate cannot verify the
  unchanged GRID module. The wrapper omitted `PKG_KERNEL`, selecting the stock
  package. An existing approved trusted kernel verifies that same signature;
  version/vermagic alone had hidden the mismatch. Signing enforcement must stay
  enabled through the unchanged `module.sig_enforce=1` boot argument.
- Native build prerequisites: the imager consumes both amd64 and arm64 package
  assets and explicitly requires kernel SPDX metadata. The recovered approved
  multi-architecture package has the correct kernel but lacks that metadata.
- Approved next slice: require/forward a pinned protected kernel package, repair
  its packaging metadata without changing kernel/module/signing bytes, verify
  the resulting artifacts, then resume ordered boot proof on the same VM.
  No credentials or protected artifact paths belong here, in chat, or in run
  results. See `dedicated-token-scope.json` and `dedicated-pull-artifacts.json`.
- The full offline matrix currently reports unrelated missing PKI coverage;
  all directly relevant vGPU, Talos, runbook and safe-sudo contracts pass.

### Latest validated state

- The rebuilt actual installer embeds the approved trusted kernel and retains
  serial/metal arguments and effective module-signature enforcement. Independent
  inspection verifies both diagnostic ISO payloads against that same kernel.
- On the same disposable VM, custom-kernel-only and kernel-plus-GRID maintenance
  boots pass real serial, QEMU-agent-only discovery, API, extension and kernel
  checks. The installed authenticated API now succeeds, with EFI/STATE and four
  disk partitions; the active kernel lacks the maintenance ISO halt flag.
- Strict native health identifies a real sequencing cycle, not memory pressure:
  `boot/startEverything/startAllServices` waits for NVIDIA CDI/persistence
  services whose driver prerequisite cannot initialize before mdev attachment.
  The single Kubernetes node and all seven core pods are Ready. This does not
  substitute for full native health or cold-boot acceptance.
- Operator decision: preserve strict full health before mdev. Build a bootstrap
  installer with the unchanged trusted kernel, GRID and QEMU but no GPU toolkit;
  after disk-only cold proof and mdev attachment, upgrade to the complete toolkit
  image and require full native health again. Do not weaken the readiness gate.
- Public CLI regression reproduced the native kubeconfig-directory export bug;
  commit `3cdb576` fixes it. Focused and relevant broader checks pass, and native
  export validates a protected regular file for the same node. An earlier empty
  diagnostic path was contained: the untracked export moved outside Git, local
  directory access was restored, and both ambient read-only probes were excluded
  from evidence. No Kubernetes mutation occurred and tracked files were unchanged.
- Commit `32cb3bf` requires distinct immutable bootstrap/final installer digests
  and the bootstrap GRID/QEMU-only composition. Native producer red-green checks
  prove both profiles and actual receipt writing. At that checkpoint staged
  lifecycle selection and post-mdev toolkit activation still needed wiring;
  the current offline consumer checkpoint is recorded below.
- Historical vendor-identity boundary: source commit `2eb1690` on an isolated
  branch had a GitHub-verified signature, canonical DCO and the tested tree,
  but unchanged native conformance failed only `GPG Identity` because it trusted
  Siderolabs maintainers. At that point no policy, signing identity, staged image
  or protected source pin changed; explicit fork-owned trust authority was
  required. Preserve that failed checkpoint, not vendor-delegation acceptance.
- The operator authorized fork-owned source authority, not a GPG/DCO exception;
  only the fork identity allowlist may change. An isolated encrypted RSA4096
  source key with one-year expiry now passes native custody and signature checks.
  Its unlock secret stays in local macOS Keychain and reaches GnuPG only through
  a private descriptor. No key material entered the checkout; kernel/GRID signing
  identity remains unchanged.
- The operator delegated trust-group selection to the fewest-member controlled
  organization, with deterministic tie-breaking, and authorized only this
  signer's membership to become public. Independent unauthenticated discovery
  now shows exactly that signer. Preserve the failed immediate readback; no
  repeated membership write was used. All other member visibility is unchanged.
- The approved publisher is a GitHub App limited to the native fork, with
  contents-write, metadata-read and one-hour installation tokens. Registry
  credentials stay unchanged. The exact public source key is now independently
  discoverable, and temporary GPG-registration privilege was removed with the
  controller's exact prior permissions restored. The source policy is unchanged;
  require actual native conformance before publication or downstream recovery.
- App owner-flow defect: the provider rejected the manifest with `Invalid GitHub
  App configuration` / `"url" wasn't supplied`. The old local process is stopped;
  its absence and lack of callback/issuer/token files are verified. The rejected
  attempt is preserved, not accepted as native completion.
- The actual rendered-form regression reproduces a missing nested webhook URL;
  its homepage survives JSON/HTML serialization. Independent review confirms
  both URLs are required and `active: false` is supported. Add only the existing
  public homepage as the inactive hook URL; no listener, event or permission is
  added. Red/green and broader offline checks pass. The separately reviewed token
  boundary now rejects 3,601 seconds, enforcing the approved one-hour maximum.
  Corrected native provider registration and one-repository App token checks now
  pass, resolving the original rejected-form path. Private auth-runtime state
  stays outside Git.
- Fork identity mapping passed the actual baseline-preserving offline contract.
  Native GPG Identity/GPG/DCO checks pass with the new authority. An unpublished
  source commit lacking the required body was preserved under a local ref, then
  corrected without changing its tree; full native conformance now passes.
  Review findings were reproduced before fixes: optimized Python accepted a
  weakened policy, and a wrong signer's output could mention the expected key.
  Explicit exception gates and parsed `VALIDSIG` signer/primary matching now
  pass optimized regressions plus real current-source re-verification. The
  signed source tree is unchanged. Final static review confirmed those fixes
  and identified publication races: mutable `HEAD` must not replace the verified
  object, and a concurrently created ref must not be fast-forwarded. Both were
  reproduced with offline native Git repositories, then fixed using the bound
  object and Git's explicit-empty expected-ref lease (atomic create-only, no
  existing-ref overwrite). Focused/broader checks pass; exact-SHA resumption stays
  read-only. Full native evidence binds the exact signed commit. Publication
  passed final independent review and clean checkpoint validation. The scoped
  App publisher then created only the isolated source branch using the immutable
  object and absent-ref lease; branch readback and provider-valid signature pass.
  The protected source pin was subsequently advanced and validated as recorded
  below; staged-image rebuilding and runtime recovery remain pending.
- Later authority is recorded: use an isolated disposable GitOps branch and a
  repository-scoped read-only Flux key, with production branches unchanged;
  claim Plex to the approved Plex Pass account through fresh private intake only
  when ready. No claim credential has been requested early.
- Current sanitized passing evidence is indexed by
  `current-passing-evidence.json`; `native-source-policy-boundary.json` and
  `policy-authority-boundary.json` preserve the original authority boundary.
  `publisher-signing-key-mint.json`, `publisher-public-membership-passing.json`
  and `publisher-authority-current-state.json` preserve authority provisioning
  history; source-policy acceptance is established by the later native
  conformance and scoped-publication receipts, not those early checkpoints.
  `publisher-public-key-registration.json` and
  `publisher-owner-gpg-scope-cleanup.json` prove public-key discovery and privilege
  restoration. App defect evidence is in `publisher-app-required-url-red.json`,
  `publisher-app-required-url-green.json`, `publisher-app-exact-hour-red.json`
  and `publisher-app-corrected-broader.json`. Acceptance remains incomplete.
  `publisher-github-app.json`, `fork-source-policy-body-amend.json`,
  `fork-source-native-conformance.json`, `source-release-security-green.json`
  and `source-publication-atomic-green.json` cover the new authority/source gates;
  `fork-source-publisher-publication.json` proves scoped atomic source publication;
  `staged-source-pin-validation.json` proves the later protected source-pin
  advancement. Staged-image rebuilding and runtime recovery remain pending.
  Full native
  health, disk-only cold boot, mdev, Flux, MetalLB, Plex endpoint/GPU allocation,
  actual NVIDIA transcoding and final guarded idempotence are not accepted.

### Current staged-lifecycle checkpoint

- The protected manifest changed only its source revision to the verified
  published commit `b6d7c6040472c4bc26b81924166f8a689f04fb1f`; compatibility
  validation and builder dry-run pass. Kernel/GRID image inputs, key bytes and
  effective signature enforcement are unchanged. Source-pin validation itself
  did not build images.
- The subsequent approved native build exited zero and published distinct
  immutable bootstrap/final references from the accepted source. The current
  output record validates, approved kernel/GRID inputs match, and old manifest,
  result and build-record snapshots remain byte-exact and private. Native build
  completion is recorded in `staged-build-attempt-1-completion.json`; it is not
  independent payload or deployment acceptance. No cache/volume cleanup or VM
  mutation was performed. A standard-library PE reader matches the previously
  verified installer kernel and both signature-enforcing command-line sections
  (`staged-payload-inspector-legacy-check.json`).
- The first new-payload inspection exported bootstrap and matched its actual
  kernel bytes to the approved hash. Its initrd integrity passes; listing failed
  because `bsdtar` exited while the decompressor still had output. Installed
  `cpio -it` lists the same three entries with both processes exiting zero
  (`staged-initrd-inventory-reader-diagnosis.json`). Original code and partial
  artifacts are retained. Resume revalidates cached bootstrap data rather than
  rebuilding/re-exporting it. Both actual kernels and boot contracts now pass,
  with a fresh cached native exit-zero receipt in
  `staged-payload-cached-native-verification.json`.
- Composition inspection exposed a coverage limit: native CPIO listing stops at
  the first archive, whose base filesystem has an empty extension manifest.
  Complete Zstd consumption did not prove enumeration of later segments. No
  composition failure or acceptance is inferred from that first carrier. The
  approved read-only standard-library checker reproduces a native-generated
  two-archive regression red, then passes exact offsets and six malformed-input
  checks (`concatenated-newc-reader-red.json` and
  `concatenated-newc-reader-green.json`). All-segment inspection now passes on
  both actual initrds: each contains two CPIO archives, with extension metadata
  and SquashFS layers in the second
  (`staged-all-initrd-segments-inventory-native.json`). Actual manifests name
  GRID and QEMU for bootstrap, with the LTS toolkit added for final; their
  `image` fields identify indexed CPIO members, not source registry references.
  Both also carry Talos's generated `modules.dep` layer. Native verification
  now exits zero (`staged-composition-native-exit.json`), with the supervisor
  independently reporting exit zero after 2m15s. Both exact compositions,
  index-only generated layers, QEMU binary/service trees and final
  CDI/persistence/runtime components pass. Shared GRID/QEMU layers are
  byte-identical across profiles; the complete GRID tree and all seven regular
  files, including all five kernel modules, match a fresh export of the approved
  immutable original input. The original primary-module hash remains unchanged
  (`staged-installer-composition-and-grid-verification.json`). This is payload
  content acceptance, not deployed health, cold-boot or GPU acceptance. The
  separate static reviewer failed at startup with zero tool calls
  (`staged-payload-verifier-review-startup-failure.json`); no review clearance is
  inferred. The initial completion receipt's untracked-path mismatch used the
  wrong listing encoding; canonical NUL-encoded comparison confirms the original
  path set and saved build record are unchanged
  (`staged-payload-content-completion-classification.json`). All prior failures,
  artifacts and caches remain preserved. Inspection added no dependency and
  performed no rebuild, VM mutation or cleanup. Commit the factual checkpoint
  before guarded bootstrap recovery.
- The lifecycle consumer now selects immutable bootstrap by default and has
  explicit bootstrap/final installed-node upgrade modes. Existing protected
  client config and QEMU-agent scope are required; upgrades never generate or
  apply cluster config, bootstrap, reset or export replacement credentials.
  Both require authenticated post-version/full health; final additionally
  requires full pre-health and native NVIDIA driver evidence before mutation.
  Runbook final activation is ordered after mdev and before Flux.
- Receipt safety was reproduced before fixes: six initial aliases and two
  links appearing after preflight actually overwrote protected client bytes in
  offline fixtures. Preflight alias rejection plus private atomic publication
  now preserve config, output regular mode-`0600` receipts and pass independent
  read-only review. This records success, not rollback of a completed upgrade.
- Eight invalid kubeconfig record values originally reached source/export.
  Final review additionally reproduced an existing private filename containing
  the path-list separator: file metadata alone did not establish single-client
  semantics. Explicit separator rejection now passes the ninth invalid case.
  All nine fail before record loading or Kubernetes probes, including with a
  valid ambient context; the valid private path with spaces remains accepted.
  The focused boundary, 22 lifecycle tests, all 9 runbook tests, builder/stack
  contracts, Bash syntax and diff checks pass in a clean execution environment.
  All four local Markdown links and two anchors across the four changed documents
  validate. The earlier host-target documentation-contract failure is retained;
  corrected documentation passes the unchanged stack contract. The unrelated
  full-matrix PKI coverage failure has not been waived or claimed green.
- Controller-only orchestration repair commit `490dead` passed four native
  tests and independent review. After operator reload, a real SDK-generated
  continuation executed the read-only canary on the same approved run. No
  target operation or deployment gate was performed by that proof.
- Fresh recovery discovery returned HTTP 200 with no exact active NetBox device.
  The operator explicitly chose the unchanged original protected target rather
  than treating an inventory label as identity. Strict known-host checking,
  native node identity, original VM hardware/disks, detached mdev and a fresh
  QEMU-agent interface matching the VM NIC are verified. A public bootstrap
  upgrade dry run passes without generation, reapplication, bootstrap, reset,
  replacement credentials or force flags (`staged-bootstrap-upgrade-dry-run.json`).
- Native tools reported no route before TLS from the harness, normal shell and
  harness PTY, while Python verified the guest certificate against the existing
  cluster CA and QEMU-derived IP. Operator permission review did not establish
  the exact OS/filter cause. The same pinned native client and preserved client
  configuration then authenticated successfully from Apple Terminal, with
  actual exit zero and the expected server version
  (`staged-bootstrap-native-api-access-restored.json`). No agent permission,
  route, credential, certificate or VM change, proxy, root bypass or replacement
  Pi session/run was used. Preserve this proven native execution context; do not
  infer that other contexts are repaired.
- The operator approved bootstrap-only recovery through the existing lifecycle
  CLI in that context after fresh scope/dry-run checks and a committed factual
  checkpoint. Preserve disk/cluster/client state and the existing typed guard;
  require the actual native exit, fresh agent endpoint, authenticated version
  and full health. This checkpoint records no upgrade or reboot. Exact cold
  disk-only boot still precedes mdev and the later final-toolkit upgrade.
- Bootstrap recovery attempt 1 passed fresh scope, installed trust and public
  dry-run checks, then the existing CLI exited 1 after a successful image pull.
  Talos stored the canonical repository-plus-digest name but looked up the
  original tag-plus-digest name; the repository and exact SHA-256 are identical
  (`staged-bootstrap-image-canonical-name-confirmation.json`). Native lookup
  fails before installer-container creation. The worker ended after 43.4s with
  no bootstrap/full-health receipt
  (`staged-bootstrap-native-upgrade-failure-boundary.json`). Preserve possible
  partial runtime effects and all attempt artifacts; no retry, rollback, reset
  or health/cold-boot/GPU acceptance is inferred. Read-only post-failure state
  reconciliation now exits zero: original hypervisor configuration and protected
  state/client/kube/build bytes are unchanged, mdev is absent, authenticated
  installed version/signature enforcement and GRID/QEMU remain, and the old
  toolkit is still present. No bootstrap receipt or full-health acceptance
  exists (`staged-bootstrap-attempt1-post-state.json`). Neither candidate image
  name appeared in the queried in-memory image-store listing; this does not
  erase the earlier native pull/lookup mismatch or prove rollback.
- The canonical-reference fix uses the already approved public lifecycle CLI
  seam: observe a failing offline tagged-digest regression before the smallest
  same-registry/repository/digest normalization, preserve digest-only inputs
  and registry ports, then validate receipts/protected bytes and relevant
  broader checks. The new public CLI regression observed four tagged-input
  failures across both profiles and registry-port cases; digest-only cases
  remained passing (`canonical-installer-reference-cli-red.txt`). The original
  red receipt's count-label mismatch is separately classified, not overwritten
  (`canonical-installer-reference-cli-red-classification.json`). A minimal
  selector change now preserves the registry/repository/digest while dropping
  only the optional tag; private receipts use that canonical image and original
  input bytes remain unchanged. Focused regression, all 23 lifecycle tests,
  nine runbook tests, stack/builder contracts, Bash syntax and whitespace checks
  pass (`canonical-installer-reference-cli-green-broader.json`). Review and
  commit the fix/documentation before any guarded native retry. Do not rebuild
  images, alter signing/credentials, use mutable tag fallback or mutate
  containerd aliases to work around this failure.
- The operator-approved isolated Pi CLI review completed with native exit zero
  and 12 read-only tool calls, but requested one P2: public config-generation
  coverage for a tagged bootstrap digest including a registry port. The actual
  review/observer failure is preserved, not clearance
  (`canonical-reference-isolated-pi-review-result.json`,
  `canonical-reference-review-observer-native.json`). Its statement that no ADR
  was present was inaccurate: the numbered ADR existed in `docs/adr/`, but the
  reviewer's filename search did not find/read it. That limitation is corrected
  separately without changing the original review.
- The existing external-subprocess public config-generation test now supplies
  a tagged bootstrap digest with a registry port, asserts the canonical native
  `gen config --install-image` argument and verifies unchanged build-record
  bytes. Temporarily restoring only the pre-fix selector produces the expected
  focused red (`canonical-reference-config-generation-p2-red.json`); restoring
  the byte-exact original canonical fix makes both focused cases, all 23
  lifecycle tests, nine runbook tests and relevant stack/builder/Bash/whitespace
  checks green (`canonical-reference-config-generation-p2-green-broader.json`).
  Production behavior did not expand. The isolated delta reviewer now exits
  zero with 11 read-only tool calls, reads all five changed files and returns
  `clear` with no findings; the independent observer also exits zero with the
  snapshot/workspace hashes unchanged
  (`canonical-reference-p2-delta-pi-review-result.json`,
  `canonical-reference-p2-review-observer-native.json`). This is fix-only review,
  not native containerd/deployment proof. At that review checkpoint, guarded
  native validation still required the normal committed checkpoint and fresh
  original-scope checks; no native upgrade retry or acceptance advance had occurred.
- The canonical fix was committed as `4601ddb69d8f1af336bd6e3343263efc7b52fbf8`.
  After a passing fresh read-only preflight and separate explicit operator
  approval, distinct bootstrap upgrade attempt2 completed in the proven Apple
  Terminal context: actual native CLI exit zero, worker exit zero, and independent
  outcome verifier exit zero after 143.24 seconds of native execution. The
  private receipt, full native health, fresh original-NIC QGA endpoint,
  authenticated expected version, installed signature enforcement and actual
  GRID/QEMU-without-toolkit extension set all pass. Original VM configuration and
  protected state/build/client/kube bytes are unchanged. Evidence:
  `staged-bootstrap-attempt2-native-worker-exit.json`,
  `staged-bootstrap-attempt2-native-upgrade-result.json`,
  `staged-bootstrap-attempt2-native-outcome-observation.json` and
  `staged-bootstrap-attempt2-native-outcome-observer.json`.
  This closes bootstrap health recovery, not exact disk-only cold boot or any
  GPU/GitOps/Plex gate. Attempt1 and all previous failure evidence remain; no
  rollback is claimed. The retired exit monitor has no recoverable state, so its
  absence was not used as success proof: actual persisted exit/health records
  establish this result. Do not relaunch either completed attempt.
- At the following offline checkpoint, exact disk-only cold boot was still
  unaccepted. The operator chose
  `vgpu_installed_disk_boot=false` to preserve the previous omitted/inherited
  boot-order behavior, with `true` selecting only `scsi0`, and approved the same
  isolated read-only Pi CLI review route. No new privileged operation is added.
  Three sequential offline red-green slices now pass: the public installed-disk
  verifier first observed nine red subcases (missing config proof for the valid
  case; fallback/ambiguous/missing-scope cases reached health), then rejects them
  before health and preserves inputs; the OpenTofu public configuration contract
  first rejected the absent opt-in input; the fake-native runbook first observed
  only two plans instead of distinct create/disk-only/mdev plans. Evidence:
  `exact-disk-only-cli-red.json`, `exact-disk-only-cli-green-broader.json`,
  `exact-disk-only-tofu-input-red.json`,
  `exact-disk-only-tofu-input-green-broader.json`,
  `exact-disk-only-runbook-order-red.json` and
  `exact-disk-only-runbook-order-final-green-broader.json`.
  The initial broader runbook failure is retained/classified: its interactive
  fixture needed one additional affirmative answer for the new confirmation;
  no guard was relaxed. Focused traces, 24 lifecycle tests, nine runbook tests,
  stack/builder contracts, native HCL format, Bash syntax and whitespace pass.
  These are offline checks, not provider validation, a live plan or cold-boot
  acceptance. Independent review and commit remain required before guarded live
  validation; mdev/final toolkit and all downstream gates remain blocked.
- The initial disk-only reviewer completed with native exit zero, 30 read-only
  calls and all twelve changed files read, but requested two P2 fixes rather than
  clearance (`exact-disk-only-pi-review-result.json`). The original failed review
  observer remains intact (`exact-disk-only-review-observer-native.json`). Both
  findings were reproduced in sequential public CLI cycles: five invalid client
  paths reached health before the private regular/nonsymlink pre-probe guard;
  three `none`/CD-ROM `scsi0` cases reached health before the disk-media guard.
  A normal disk with `media=disk` remains accepted. Focused traces, 24 lifecycle
  tests, nine runbook tests and relevant broader checks now pass
  (`exact-disk-only-private-client-p2-red.json`,
  `exact-disk-only-private-client-p2-green.json`,
  `exact-disk-only-media-p2-red.json`,
  `exact-disk-only-two-p2-final-green-broader.json`). The isolated delta reviewer
  now exits zero with 26 read-only tool calls and all twelve changed files read;
  it returns `clear` with no findings, and the independent observer exits zero
  with unchanged snapshot/workspace hashes
  (`exact-disk-only-p2-delta-review-result.json`,
  `exact-disk-only-p2-delta-review-observer-native.json`). This clears the code
  delta only. Normal commit and fresh protected provider/scope/plan validation
  still precede any separately authorized live cold-boot acceptance.
- The reviewed disk-only safeguards were committed as
  `6acfa28ac43312e98f3c2b45262a24c77d7c88b0`. Actual native validation with the
  existing locked provider passed and saved one original-VM in-place
  boot-order-only plan. After separate explicit operator approval, that pinned
  plan and one existing guarded cold stop/start completed in Apple Terminal.
  Apply, committed public installed-disk verifier, worker and outcome observer
  all exited zero; native execution took 182.27 seconds. Exact `scsi0`-only boot,
  changed native boot ID, fresh original-NIC QGA, authenticated expected version,
  approved kernel/signature enforcement, GRID/QEMU without toolkit/mdev and full
  native health pass. Original disks and controller lineage/identity are
  preserved. The intended controller boot-order state change is recorded;
  client/build/kube/tfvars bytes remain unchanged. Private pre-apply state/config
  snapshots and the health receipt are retained. Evidence:
  `exact-disk-only-native-cold-boot-observation.json`,
  `exact-disk-only-native-cold-boot-health-boundary.json` and
  `exact-disk-only-native-cold-boot-acceptance-reconciliation.json`.
  Only `authenticatedColdDiskBoot` advances; no rollback or full-workflow
  idempotence is claimed. Do not relaunch the completed apply/cold-boot worker.
- The subsequent read-only mdev-plan validation passed in Apple Terminal:
  collector, worker and outcome observer exited zero after 12.59 seconds.
  Fresh original scope, exact disk-only boot, full bootstrap native health and
  approved GPU parent/mapping/profile/capacity pass. The private saved plan is
  one original-VM in-place `hostpci` update, preserving `scsi0`-only boot and
  rejecting replacement, disks or unrelated configuration changes. VM config
  and protected state/client/build/kube/tfvars bytes remain unchanged. Evidence:
  `mdev-readonly-native-observation.json` and
  `mdev-readonly-native-plan-health-boundary.json`. Capacity is not reserved;
  recheck before any apply. No mdev/GPU acceptance advances from plan success.
- Locked provider `bpg/proxmox` 0.114.0 marks `hostpci` changes restart-required.
  Its source and the actual saved plan confirm `reboot_after_update=true`:
  update the PCI configuration, shut down the agent-enabled VM (force-stop may
  occur after its existing timeout), wait stopped, then start and wait running.
  No extra cold-reboot helper is needed. Evidence:
  `mdev-provider-attachment-lifecycle-facts.json` and
  `mdev-provider-saved-plan-lifecycle-inspection.json`. The operator separately
  authorized one pinned-plan apply with that provider lifecycle, fresh strict
  guards, private pre-state/config snapshots and actual guest NVIDIA/health
  verification. This checkpoint records preparation only: no attachment,
  restart or final-toolkit upgrade has been executed. No rollback is inferred.
- Sanitized passing receipts: `staged-source-pin-validation.json`,
  `staged-upgrade-receipt-alias-green.json`,
  `staged-upgrade-receipt-race-green-broader.json`,
  `runbook-kubeconfig-pre-source-green-broader.json`,
  `staged-lifecycle-final-offline-validation.json`,
  `staged-lifecycle-final-review-resolution.json`,
  `staged-build-attempt-1-completion.json`,
  `staged-payload-inspector-legacy-check.json`,
  `staged-all-initrd-segments-inventory-native.json`,
  `staged-installer-composition-and-grid-verification.json`,
  `staged-bootstrap-native-api-access-restored.json` and
  `controller-autocontinuation-live-proof.json`. Failure receipts are retained,
  including the locator/reviewer startup errors with no repository findings.
  Full staged-consumer review and separator-fix verification remain clear.
  Native payload-content checks, restored bootstrap full native health and exact
  authenticated disk-only cold boot now pass. Mdev, final toolkit/full health,
  Flux, MetalLB, Plex endpoint/GPU allocation, actual NVIDIA transcoding and final guarded
  idempotence remain unaccepted.

## Dependencies

- Talos foundation branch and the approved Proxmox/OpenTofu lifecycle model.
- A separately approved protected test environment and NVIDIA licensing.
