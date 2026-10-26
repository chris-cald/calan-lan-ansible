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
  Authenticated installed-disk Talos remains unproven.
- Follow-up Babysitter run: `01M5WJP6RNWRE7V9GE3F59WCG2`. Evidence remains
  outside the checkout; the work item stays active until every real gate passes.
- Reproduction: authenticated API fails twice with unknown TLS authority, while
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

## Dependencies

- Talos foundation branch and the approved Proxmox/OpenTofu lifecycle model.
- A separately approved protected test environment and NVIDIA licensing.
