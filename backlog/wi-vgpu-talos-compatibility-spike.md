---
$schema: schemas/vgpu-spike-legacy.json
type: work-item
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
  reboot, mdev, Flux, the explicitly approved proof load balancer below, Plex
  reachability, GPU allocation, actual NVIDIA hardware transcoding, then final
  guarded idempotence.
- Registry access is resolved: the dedicated expiring token grants exactly
  `read:packages` and can read all three required immutable artifact digests.
  The credential and its native Talos auth document remain outside the checkout.
  No builder credential was copied and no artifact visibility was changed.
  Authenticated installed-disk Talos, complete bootstrap native health and exact
  authenticated disk-only cold boot are now proven. Separate read-only mdev
  reconciliation and final-toolkit full native health also passed; this does not
  rewrite the failed original attachment outcome or accept GPU/GitOps/Plex gates.
- DHCP scope amendment: the operator explicitly selected a guarded kube-vip DHCP
  proof instead of the not-yet-deployed MetalLB plan. This changes the prospective
  proof load-balancer gate only; retain historical false MetalLB evidence and
  amend the same run's acceptance contract without changing replayed task inputs.
  Static Candidate A was not approved. Source/image pinning, offline checks,
  public-only review and real lease acquisition, renewal, expiry safety,
  collision avoidance and restart proof remain mandatory. A one-shot lease or
  a source review is not a durable VIP proof. The documented experimental DHCP
  behavior is not waived. Scoped guest macvlan/network capabilities are allowed
  after validation, not Proxmox-host privilege expansion, machine-configuration
  or taint changes, extra generic lease daemons, router/IPAM writes or cleanup.
  No DHCP request or new load balancer has been deployed. Authority:
  `dhcp-kube-vip-guarded-proof-authority.json`. The official source candidate is
  v1.3.1 at `6da770eac1eed9409a9feaccda3d782c94424c24`. Task 19's independent
  public-only audit completed native zero/observer one with `changes-required`:
  42 read-only public calls, all 13 required whole files covered, all 197
  snapshot/source hashes unchanged. It identified active-lease expiry/error,
  changed-address datapath and pre-existing-interface ownership hazards. These
  are source findings, not live runtime reproductions. Parent source inspection
  substantiates the expiry/error and ownership hazards; changed-address behavior
  still needs real-boundary reproduction including service-watch side effects.
  Official upstream main has identical bytes in the three affected core files;
  the known merged lifecycle fix is not clearance, and no fixed image is verified.
  The operator separately authorized a bounded offline TDD repair at real DHCP
  and Service APIs with isolated synthetic external peers, minimum fixes/tests,
  public-only review and a normal local commit. Preserve pristine source and the
  failed review. This does not authorize publication, credentials/new signing
  identities, upstream submissions or any live change. Task 20 remains open;
  the current process/acceptance bytes and historical false MetalLB flag remain
  untouched (`kube-vip-dhcp-bounded-offline-repair-authority.json`).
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
  verification. At that checkpoint, attachment/restart remained unexecuted;
  no final-toolkit upgrade or rollback was claimed.
- The authorized mdev attempt has now completed: saved-plan apply and public
  installed-disk/full-native-health verifier exited zero, and actual guest
  NVIDIA PCI/driver initialization passed. Worker and outcome observer exited
  one after 150.54 seconds at the final controller-state guard. The additional
  delta was `mac_addresses`: optional/computed aggregate output absent from the
  saved configuration, alongside the intended `hostpci` change. Configured NIC,
  original disks/boot/VM identity and controller lineage remain unchanged; the
  original NIC is retained in the refreshed aggregate. Protected non-state
  input bytes, before/post-failure state snapshots, native backup and GPU evidence
  are preserved. The final receipt was not written. Evidence:
  `mdev-native-attachment-failure-boundary.json`,
  `mdev-native-attachment-postfailure-state-classification.json` and
  `mdev-native-attachment-unconfigured-mac-classification.json`.
  Preserve the failed result and never relaunch/reapply or restart to repair it.
- Ranked reconciliation hypotheses: (1) the post-state guard misclassifies an
  unconfigured optional/computed aggregate as configuration (supported by saved
  config/schema/delta); (2) actual NIC/disk/boot drift (refuted by unchanged VM
  config and configured state); (3) wrong controller/VM identity (refuted by
  preserved lineage/identities and advanced serial). The operator approved a
  narrow offline red-green fix at the saved-plan/config/state/schema boundary,
  independent public-snapshot read-only review, then fresh native read-only
  scope/GPU/full-health proof. Explicit MAC configuration and real NIC/disk/boot/
  lineage changes must still fail. Do not broadly ignore optional/computed
  fields, refresh or mutate controller state, or advance mdev/toolkit acceptance
  before actual reconciliation proof. No final-toolkit authority is added.
- The original state-guard failure was reproduced twice offline at that exact
  JSON boundary (`mdev-reconciliation-state-guard-red.json` and
  `mdev-reconciliation-state-guard-red-repeat.json`).
  Three sequential red-green slices cover the narrow unconfigured aggregate,
  preserved controller/VM identity and complete saved-config proof. Focused and
  broader fixtures now pass 31 cases plus an optimized-Python security rejection
  (`mdev-reconciliation-state-guard-final-green.json`); explicit MAC and other
  optional/computed changes, real NIC/disk/boot/VM/lineage drift, wrong mdev and
  incomplete proof remain rejected. A distinct mutation-free native reconciler
  was prepared for independent public-snapshot review; fresh native
  reconciliation remains unrun. The original failed worker/result and all state
  snapshots remain bound and unchanged. Normal checkpoint commit and separate
  fresh read-only native proof still precede acceptance.
- The independent isolated public-snapshot review completed with native exit
  zero, but its outcome observer exited one with `changes-required`: 37 actual
  read-only tool calls, all 14 required source/context files read, no error stop,
  and snapshot/source hashes unchanged at observation. Three P1 findings remain:
  the fresh VM-config branch still rejects attached `hostpci` before requiring
  it; applied/planned mdev must also bind to the preserved handoff profile; and
  an arbitrary/truncated expressions dictionary is not a trusted completeness
  proof. Evidence: `mdev-reconciliation-review-result.json` and
  `mdev-reconciliation-review-outcome-observer.json`. Source inspection confirms
  the gaps; preserve this review and fix each with a failing public-boundary
  regression, minimal correction and focused/broader green, then independently
  review the delta. No native reconciliation, reapply, reboot, refresh or toolkit
  work is authorized by this failed code review. Mdev acceptance remains false.
- Three sequential public-boundary red-green slices now address those P1s:
  the actual reconciler accepts one correctly attached mdev and rejects detached,
  substituted or duplicate devices before fresh QGA; applied and planned mdev
  bind to the preserved handoff profile; and a complete resource-config
  fingerprint is frozen from the original immutable plan via pinned local
  OpenTofu, then supplied as trusted context outside untrusted JSON. The operator
  chose that fingerprint boundary. Truncated/substituted configuration cannot
  manufacture absence proof. Original reviewed sources and all red evidence are
  preserved (`mdev-reconciliation-attached-vm-p1-confirmed-red.json`,
  `mdev-reconciliation-handoff-binding-p1-red.json`,
  `mdev-reconciliation-config-fingerprint-p1-red.json`). Focused/broader green:
  37 state cases, three missing/invalid/wrong trusted-context rejections, nine
  real-reconciler external-boundary traces and 19 unchanged GPU cases, including
  optimized-Python security rejection
  (`mdev-reconciliation-three-p1-final-green.json`). The trace uses only synthetic
  files and faked external subprocess/HTTPS boundaries, not protected inputs or
  target commands. Independent delta review, normal commit and fresh native
  read-only proof remain required; no original apply/reboot/refresh is repeated.
- The independent P1 delta review completed with native exit zero and outcome
  observer exit one (`changes-required`): 28 read-only calls, all 17 required
  source/context files read, no error stop and unchanged snapshot/source hashes
  at observation. Two P1 findings remain: integrity-bind the actual before-state
  and VM-config snapshot paths consumed by the reconciler with dedicated frozen
  hashes before and after proof; and bind the complete effective PCI options,
  including `rombar`, to the approved plan rather than allow any value. Evidence:
  `mdev-reconciliation-p1-delta-review-result.json` and
  `mdev-reconciliation-p1-delta-review-outcome-observer.json`.
  Preserve this review; add focused regressions/minimal corrections, broaden
  checks and independently review the next delta. Native reconciliation and
  mdev/toolkit acceptance remain blocked; no target probe or mutation occurred.
- The operator chose exact locked-provider effective PCI values, without a new
  plan or VM change. Sequential real public-boundary reds reproduced consumed
  snapshot pointer substitution and unplanned ROMBAR acceptance at both state
  and VM-config seams. Corrections bind the actual consumed snapshot paths,
  privacy/type/link properties and dedicated hashes to preserved historical
  evidence, cache validated bytes and recheck after proof. One shared projection
  compares all eight PCI fields, preserving provider unset/false versus Proxmox
  omitted/true ROMBAR semantics; wrong, missing, extra and duplicate options fail.
  Complete raw PCI values are frozen from the unchanged original plan, not from
  current unvalidated state. Parent inspection also found and reproduced a
  NetBox fail-open: failed HTTP discovery was treated as zero exact matches.
  Successful HTTP 200 plus a valid results list is now required before the
  original-target fallback. Evidence: `mdev-reconciliation-consumed-baseline-p1-red.json`,
  `mdev-reconciliation-complete-pci-state-p1-red.json`,
  `mdev-reconciliation-complete-pci-vm-config-p1-red.json`,
  `mdev-reconciliation-netbox-fail-closed-red.json` and their green receipts.
  Focused checks pass 46 state cases plus three trusted-context rejections,
  28 real-reconciler external-boundary traces, 19 unchanged GPU cases and optimized
  security rejection. Those traces use synthetic files/fake external boundaries
  and deliberately stop before real QGA; they are not native full-proof success.
  Both historical reviews and prior source versions remain preserved. A new
  independent delta review, normal checkpoint commit and fresh native read-only
  GPU/full-health reconciliation are still required. No target contact, reapply,
  reboot, state refresh, toolkit activation or acceptance advance occurred.
- The baseline/PCI/NetBox delta reviewer has finished; no native review worker
  remains active. Native exit was zero, but the outcome observer exited one with
  `changes-required`: 22 read-only calls, all 19 required source/context files
  read, settled/no error stop and unchanged source/snapshot hashes at observation
  (`mdev-reconciliation-baseline-pci-delta-review-result.json`). It reported two
  P1s. One is confirmed by actual failing JSON-CLI regressions: missing or null
  pre-attachment `hostpci` must not stand in for an explicitly empty list
  (`mdev-reconciliation-explicit-empty-before-pci-red.json`). The second claim,
  that both VM-config snapshots drop PCI lines, is refuted: only current-config
  PCI lines are filtered; all original lines remain in the comparison. A
  synthetic public external-boundary check against the unchanged frozen worker
  rejects an original unmanaged PCI line before QGA
  (`mdev-reconciliation-baseline-pci-review-prior-pci-countercheck.json`). Preserve
  the raw review and this counterevidence; it is not overall clearance. Next:
  minimal explicit-empty-list correction, persistent missing/null and prior-PCI
  regressions, focused/broader validation and a new independent changed-source
  delta review before normal commit/fresh native read-only proof. The user-observed
  lack of active workers reflects the completed reviewer, not authorization to
  relaunch it (`mdev-reconciliation-review-worker-observation.json`). No target
  probe, mutation, native reconciliation or acceptance advancement occurred.
- The confirmed explicit-empty pre-attachment PCI P1 now has a persistent
  public-CLI red and the minimal one-conditional correction: require `hostpci`
  to equal `[]`, not merely be falsy. Missing/null, empty object/string, false
  and zero are rejected. The prior-PCI VM-config countercheck is now persistent
  too, without changing the already-correct native worker/comparison. Evidence:
  `mdev-reconciliation-explicit-empty-before-pci-persistent-red.json`,
  `mdev-reconciliation-explicit-empty-before-pci-focused-green.json` and
  `mdev-reconciliation-explicit-empty-before-pci-broader-green.json`.
  Focused/broader green covers 52 state cases, three trusted-context rejections,
  29 real-worker fake external-boundary traces, 19 unchanged GPU cases and
  optimized-Python security rejection; stack/diff checks pass. Original reviewed
  sources and all failed results remain preserved. A new independent changed-source
  delta review is still required, followed by normal commit and fresh read-only
  native GPU/full-health reconciliation. No reviewer/native gate was relaunched,
  no target was contacted or changed, and no acceptance flag advanced.
- The explicit-empty-baseline changed-source delta review has now genuinely
  cleared: native exit zero, outcome observer zero, settled `clear` with no
  findings, 21 read-only calls and all 20 required source/context files read.
  All 21 snapshot/instruction files and mapped sources were unchanged at
  observation; every actual tool path stayed inside the public snapshot.
  Evidence: `mdev-reconciliation-empty-baseline-delta-review-result.json` and
  `mdev-reconciliation-empty-baseline-delta-review-public-path-check.json`.
  Preserve all historical failed reviews and counterevidence. This is only code
  clearance: normal checkpoint commit and fresh separately guarded native
  read-only scope/NVIDIA GPU/full-health reconciliation remain unperformed.
  Mdev/toolkit, hardware transcode and end-to-end idempotence acceptance remain
  false; no target operation or new mutation authority was inferred. Record the
  normal checkpoint in `mdev-reconciliation-checkpoint-commit.json` before native proof.
- The reviewed documentation checkpoint is now committed and validated in
  `mdev-reconciliation-checkpoint-commit.json`: exact two-file scope, normal
  hooks, DCO and all 705 unrelated paths preserved, no push or target change.
  The operator explicitly chose this checkout's existing unsigned-commit policy
  (`mdev-reconciliation-checkpoint-signing-policy-decision.json`); the separate
  fork-source GPG/DCO and kernel/GRID trust remain unchanged. The overly strict
  signing-config preflight failure is preserved, not bypassed silently.
- Distinct native read-only launch/outcome adapters and an exclusive native exit
  recorder are now offline-green after actual reds. Twenty-four synthetic-home
  cases cover launch acceptance versus actual outcome, replay/input/plan/old
  evidence rejection, false apply authority, required GPU/full health, unchanged
  current state, receipt binding/privacy/link safety, actual worker exits and a
  late exit-receipt symlink that cannot clobber a client. An intermediate false
  pass on a receipt-validation exception was reproduced and fixed by resetting
  acceptance in the exception path; its failed green/classification are retained.
  Evidence: `mdev-reconciliation-native-adapter-red.json`,
  `mdev-reconciliation-native-command-red.json`,
  `mdev-reconciliation-native-adapter-and-command-green.json` and
  `mdev-reconciliation-native-adapter-broader-validation.json`. The previously
  cleared native worker/state/PCI/GPU code is unchanged; broader 52 state,
  three trusted-context, 29 external-boundary and 19 GPU checks still pass.
  Only a private final-gate draft exists. Independent review of these new
  adapters and a normal checkpoint must precede publishing final native launch
  bindings and the separate read-only Apple Terminal gate. No native operation
  or acceptance advancement has occurred.
- The native-adapter review completed native zero/observer one with
  `changes-required`, 18 read-only calls/all 18 required files and unchanged
  source/snapshot hashes at observation; every actual tool path was public-only
  (`mdev-reconciliation-native-adapter-review-result.json`). Its two claims of
  `open('w')` contradict the frozen source: all three receipt writes already use
  exclusive `open('x')`. Unchanged-observer symlink/existing-file countercases
  confirm no protected input or prior evidence overwrite. The raw failed review
  is retained, not relabeled as clearance.
- A genuine nearby replay gap was separately reproduced: a pre-existing launch
  receipt could still request GUI dispatch if the private optional marker list
  omitted that receipt. The minimal correction makes the fixed open-request and
  launch-receipt guards mandatory before dispatch. Existing checker cases now
  pass 28 scenarios including both no-overwrite counterexamples and the actual
  replay regression (`mdev-reconciliation-native-launch-replay-red.json` and
  `mdev-reconciliation-native-launch-replay-green.json`). No observer rewrite,
  new architecture or target operation was needed. Focused changed-source review
  remains required before the actual read-only native gate.
- The operator removed one-iteration-per-message pacing and authorized progress
  through ready steps in this same run until a genuine failure/input/approval or
  asynchronous wait, without polling/self-prompt loops or new general-purpose
  scaffolding. After fresh read-only original-VM identity/NVIDIA/full-health
  proof passes, the exact already-built final toolkit may be activated through
  the reviewed upgrade CLI/guest power cycle and strict pre/post checks, followed
  by the previously approved isolated deployment/transcode/idempotence path.
  Authority: `continuous-progress-and-conditional-final-toolkit-authority.json`;
  Task 12 remains blocked by Tasks 11/10. No toolkit apply is allowed before that
  proof, and no host/reinstall/extra-target/credential/trust/cleanup authority is added.
- Focused replay-delta confirmation now genuinely clears the existing native
  adapters: native zero/observer zero, settled `clear`/no findings, 27 read-only
  calls and all 19 required files read, source/snapshot hashes unchanged at
  observation and every actual tool path within the public snapshot. Evidence:
  `mdev-reconciliation-native-replay-delta-review-result.json` and
  `mdev-reconciliation-native-replay-delta-review-public-path-check.json`.
  Preserve the previous failed review and exclusive-open counterevidence.
  Record the final adapter checkpoint in
  `mdev-reconciliation-native-adapter-checkpoint-commit.json`, then publish the
  existing read-only gate's exact source/metadata/current-state bindings and run
  fresh original-scope/NVIDIA/full-health proof in the proven Apple Terminal
  context. Code clearance alone advances no mdev/toolkit/transcode/idempotence
  acceptance; the conditional toolkit approval remains gated by real proof.
- The actual separate native READ-ONLY reconciliation now passed in the proven
  Apple Terminal context: worker, native result, public installed-disk/full-health
  verifier and outcome observer all exited zero in 12.55 seconds. Fresh original
  host/node/VM/NIC-QGA identity, exact scsi0 plus approved mapped mdev, authenticated
  approved kernel/effective signatures, bootstrap without toolkit, actual NVIDIA
  PCI/proc driver initialization and full native health all passed. Current
  post-mdev controller state and every protected non-state input are byte-unchanged;
  original failed apply/result/snapshots and missing old health receipt remain
  preserved. Only the distinct new private GPU/health proof is accepted.
  Evidence: `mdev-native-reconciliation-health-boundary.json`,
  `mdev-native-reconciliation-observation.json` and
  `mdev-native-reconciliation-acceptance-reconciliation.json`.
  Only required `mdev` acceptance advanced; Tasks 11/10 are complete. No reapply,
  power change, state refresh, rollback claim, toolkit or transcode acceptance
  was inferred. Record this factual boundary in
  `mdev-native-reconciliation-proof-checkpoint-commit.json`; the user's conditional
  exact-final-toolkit approval can now proceed via the existing reviewed CLI and
  its strict fresh pre/post native health/driver guards on the original VM only.
- Final-toolkit activation is now genuinely complete through the existing
  reviewed final-upgrade CLI: actual native exit zero, exact approved immutable
  final receipt and strict pre/post native health passed. A separate read-only
  observation then completed all 12 official-client probes with zero exits,
  including fresh original-NIC QGA/Kubernetes node binding, actual approved
  kernel, effective `module.sig_enforce=1`, NVIDIA proc driver, installed toolkit
  extension, completed CDI generation and running persistence service. Every
  current state/non-state byte and all historical failed evidence remain intact.
  Evidence: `final-toolkit-health-boundary.json`,
  `final-toolkit-acceptance-reconciliation.json` and `post-final-readonly1-result.json`.
  The initial log-only observer lacked a kernel field; actual native proc evidence
  closed that gap without repeating upgrade. Task 12 is complete. No Kubernetes
  GPU allocation, Flux, MetalLB, Plex endpoint/transcode or idempotence is claimed.
- Live discovery found one Ready, control-plane-tainted node and seven Running
  core pods, but no Flux/MetalLB/Plex, GPU capacity, RuntimeClass or storage class.
  The operator chose a minimal disposable overlay: retain node taints/Talos config,
  scoped tolerations/NVIDIA runtime/plugin and a uniquely owned retained static
  10Gi Plex PV/PVC on this original VM, no formatting/storage controller/volume
  reuse. Existing origin plus a new disposable proof branch and separate protected
  repository-read-only Flux key are explicitly approved; production refs and
  publisher credentials remain untouched
  (`isolated-plex-deployment-and-netbox-access-decision.json`, Task 13).
- NetBox IPAM permission diagnosis is corrected: the earlier HTTP 403 was a
  Cloudflare browser-signature response from one client, not evidence of missing
  NetBox RBAC. The already-proven native HTTP client validates prefix and tag
  reads with HTTP 200 on NetBox 4.6; no token, WAF, TLS or proxy policy changed
  (`netbox-effective-read-permissions-validation.json`). The generic candidate
  `metallb` tag does not exist, and no approved allocation selector/pool was supplied.
  Task 14 must resolve that real operator-allocation boundary without guessed
  LAN/DHCP space or unnecessary permission expansion. Task 15 waits for Tasks
  13/14 before MetalLB/Plex, actual NVIDIA transcode and guarded idempotence.
  Record the final-toolkit factual checkpoint in `final-toolkit-proof-checkpoint-commit.json`.
- Direct service discovery now replaces the superseded manual fingerprint/DHCP
  prompt. Existing `gh` authentication read the complete repository deploy-key
  list: its sole prior key differed from the prepared Flux key. One explicitly
  approved registration installed only the exact prepared key; independent API
  readback proves `read_only=true`, one exact match and unchanged prior keys.
  The single approved post-correction exact-key `git ls-remote` then exited zero
  with existing host trust and no agent/owner credential fallback. Evidence:
  `gh-existing-repository-deploy-key-read-outcome.json`,
  `gh-exact-flux-reader-key-registration-outcome.json`,
  `flux-reader-after-actual-registration-read-check-outcome.json` and
  `isolated-flux-access-verified.private.json`. Preserve both old authentication
  failures and completed registration; do not repeat them. No Flux deployment
  acceptance is implied by source access.
- Firewalla MCP startup failed because declared runtime dependencies were absent.
  The operator approved restoration from its unchanged lockfile with install
  scripts disabled and only while no local dependency directory existed. Actual
  install zero in 4.35 seconds changed the offline resolution red exit one to
  green zero; all 68 preexisting source/lock/build file bytes and modes, Git
  refs/status and MCP configuration remained unchanged. One approved reconnect
  exposed 19 tools, without pairing/key/configuration changes or cleanup
  (`firewalla-locked-runtime-restore-outcome.json`,
  `firewalla-locked-runtime-reconnect-observation.json`, completed Task 16).
- An authenticated read supplied actual DHCP ranges, gateway and matching LAN
  interface/subnet. Only a private DHCP/interface projection was retained from
  that existing result; no repeat router read or actual addresses belong here
  (`firewalla-authoritative-dhcp-read-boundary.json`). The preexisting VLAN-tool
  redactor also disclosed unrelated Wi-Fi/mesh string-key fields in the tool
  response. Actual values are not repeated or copied into work-item artifacts.
  Broad configuration reads stopped; synthetic-only testing at the real public
  tool callback reproduced the privacy failure with desired zero/actual one
  (`firewalla-get-vlans-synthetic-redaction-red-outcome.json`). Task 17 and
  `firewalla-redaction-defect-work-item.json` track containment; source fix,
  rebuild/reconnect and any credential/network rotation need separate authority.
  Do not treat DHCP exclusion alone as a reserved/free MetalLB allocation; static
  reservations, existing allocations and explicit pool approval remain gates.
  Checkpoint evidence: `direct-source-and-dhcp-discovery-checkpoint-commit.json`.
- The separately approved Firewalla source repair is now committed as
  `aca28593a7bc7508785833104baffc42e3293209`, with normal repository hooks,
  existing signing policy and DCO; no push or replacement signing identity.
  Exact string `key` fields are masked through generic, JSON-preserving recursion;
  an explicitly approved VPN final-output guard closes the other reviewed path.
  Six persistent synthetic tests invoke real VLAN/VPN callbacks, preserve
  non-string fields and literal JSON prototype-named properties, and leave inputs
  unchanged. Each accepted review finding has a separate failing regression and
  passing correction; all three failed reviews and original/build versions remain
  intact. The fourth public-only review actually settled clear, native/observer
  zero, all 13 required whole-file reads, all 14 hash bindings unchanged and every
  actual tool path public (`firewalla-json-own-property-delta-review-result.json`).
  Committed TypeScript build, all six tests and original reproduction exit zero
  (`firewalla-committed-redaction-build-validation-outcome.json`).
  One approved adapter reconnect loaded the committed build and 19 tools.
  A separate bounded native SDK check called only the real compiled `get_vlans`
  once: all eight sensitive string fields were masked, with zero unmasked fields;
  only DHCP data was projected privately, not the broad reply
  (`firewalla-committed-native-vlan-privacy-check-outcome.json`). Existing key and
  MCP-configuration bytes remained unchanged; no live VPN, router-setting,
  credential-rotation or IPAM writes occurred. This clears Task 17's forward
  output-safety gate, not the historical transcript exposure: owner credential
  rotation remains separate. Resume only private, minimal read-only projections;
  static/IPAM exclusions and explicit reserved-pool approval still gate MetalLB,
  and no Flux/Plex/transcode/idempotence acceptance advances here.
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

## Remaining Plex work graph

The [Plex completion item](wi-plex-completion.md) tracks the remaining gated
work and the current sanitized checkpoint. This additive link does not rewrite
any historical outcome above or declare this compatibility spike completed.
