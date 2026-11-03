# Talos vGPU compatibility spike

The vGPU spike is a production gate. Keep the protected manifest outside Git;
it records the exact host, Talos, guest-driver, and optional NVENC inputs.

## Protected extension-build input

Create a flat YAML manifest outside the checkout:

```yaml
# Placeholders only. Never commit artifact paths, GPU details, or credentials.
gpu_model: PLACEHOLDER
vgpu_profile: PLACEHOLDER
proxmox_version: PLACEHOLDER
host_vgpu_manager_branch: PLACEHOLDER
talos_version: PLACEHOLDER
talos_kernel: PLACEHOLDER
guest_driver_branch: PLACEHOLDER
license_reviewed: true
compatibility_reference: https://vendor.example/compatibility-matrix
extension_source: protected Talos/extensions forks
guest_driver_artifact_path: /protected/NVIDIA-Linux-grid.run
guest_driver_artifact_sha256: SHA256_OF_GUEST_DRIVER
nvenc_patch_enabled: false
talos_source_url: https://git.example.invalid/platform/talos.git
talos_source_revision: 40_HEX_GIT_COMMIT
extensions_source_url: https://git.example.invalid/platform/extensions.git
extensions_source_revision: 40_HEX_GIT_COMMIT
builder_workspace: /protected/talos-vgpu-builder
builder_registry: registry.example.invalid/calan
kernel_package_image: registry.example.invalid/calan/kernel-package@sha256:IMAGE_DIGEST
build_result_path: /protected/talos-vgpu-builder/result.json
extension_output_path: /protected/talos-vgpu-extension.json
# Required only when nvenc_patch_enabled is true:
# nvenc_patch_source: https://example.invalid/source
# nvenc_patch_revision: immutable-reviewed-revision
# nvenc_patch_sha256: SHA256_OF_PATCH_ARTIFACT
```

Validate it without contacting a host:

```sh
python3 tests/validate_vgpu_compatibility_manifest.py \
  /absolute/path/vgpu-compatibility.yml
```

A passing manifest is an input gate, not a deployment. Build the signed kernel,
GRID/vGPU extension, and installer on the protected builder with:

```sh
python3 talos/vgpu-extension/build.py /absolute/path/vgpu-compatibility.yml
```

The builder requires the explicit immutable `kernel_package_image`; it never
infers a stock package. Match its actual embedded signing identity to the GRID
module and verify native package platform/SPDX metadata before image assembly.

The build record must include distinct immutable `bootstrap_installer_image`
and final `installer_image` references. Bootstrap contains the same trusted
kernel and GRID modules plus QEMU agent, without the GPU toolkit. Require full
native Talos health and authenticated disk-only cold boot before mdev attachment;
then upgrade to the final toolkit image and require full native health again.
GPU-dependent toolkit services must not create a circular pre-mdev readiness
gate, and readiness checks must not be weakened to bypass it.

### Native installer payload verification

Inspect actual exported immutable installers, not only build records. Enumerate
all concatenated CPIO archives and bind extension metadata to their actual
SquashFS members; metadata `image` values identify archive paths, not source
registry references. Inspect both profiles' complete extension filesystems. A
Talos-generated `modules.dep` layer is permitted only as module-index data, not
an additional runtime extension. Compare actual kernel bytes and the complete
GRID filesystem, including every regular file's bytes, against approved
immutable inputs. Metadata names and matching version/vermagic are not module
trust proof. Payload checks do not replace any native health or hardware gate.

The lifecycle CLI selects bootstrap for new generated configurations. Recover an
installed node with its existing protected state/client configuration and
`--upgrade-installer bootstrap`; activate toolkit with `--upgrade-installer final`
only after mdev. Both modes remain dry-run by default and require the existing
typed apply confirmation. They use native state-preserving powercycle upgrades,
not configuration reapplication, bootstrap, reset or reinstall. Final mode checks
full pre-health and NVIDIA driver initialization before mutation; both modes
require authenticated version and full native health afterward. Read the
[lifecycle contract](../talos/vgpu-extension/README.md#state-preserving-installed-node-upgrades)
for input, private-receipt and rollback limits.

A selected installer reference may contain both a tag and digest. The lifecycle
passes its canonical digest-only repository name to Talos, retaining the exact
registry/port, repository and SHA-256; it never substitutes a mutable tag or
rewrites the protected build record. The private upgrade receipt identifies this
canonical image. This prevents native containerd lookup from disagreeing with
the name produced by a successful image pull.

Before exporting the generated record or probing Kubernetes, validate its
explicit `KUBECONFIG` as one nonempty absolute readable private regular nonempty
file outside the checkout. Reject links, path lists and ambient-context fallback;
do not chmod an invalid path as a repair. Passing offline checks or recording a
successful upgrade receipt does not prove disk-only cold boot, staged artifact
payload identity, GPU allocation, Plex transcoding or end-to-end idempotence.

The separate disk-only checkpoint uses the default-disabled
`vgpu_installed_disk_boot` OpenTofu input: `false` omits the boot-order override;
`true` selects only `scsi0`. The runbook enables it only after authenticated
installation, saves a separate `.disk-boot` plan, requires explicit confirmation,
then cold reboots before verification and mdev attachment. Its later mdev plan
preserves disk-only boot. Inspect saved plans for in-place boot-order-only changes;
never replace the installed VM/disks to validate this gate.
`--verify-installed-disk-boot` requires an explicit hypervisor target and a
nonempty private regular nonsymlink client before any probes, then uses fresh
QEMU-agent discovery and reads the VM configuration before native health. Missing
or duplicate disk/boot entries, empty/`none` volumes, CD-ROM media and any fallback
order are rejected. The verifier
itself is read-only and does not attest that a cold reboot occurred; independent
cold-boot evidence and authenticated full health remain required.

The protected disposable proof has now passed that complete checkpoint using
reviewed commit `6acfa28ac43312e98f3c2b45262a24c77d7c88b0`: actual pinned-plan
apply, one guarded cold stop/start and the public verifier completed with zero
exits, a changed boot ID, exact disk-only boot and full authenticated health.
Original disks, controller lineage and protected client/build/kube/tfvars bytes
are preserved; the intended boot-order controller-state change is recorded.
`exact-disk-only-native-cold-boot-health-boundary.json` records the proof outside
Git. At that checkpoint, mdev/final toolkit and GPU/Plex/transcoding/idempotence
remained unaccepted; later separate proofs and current gates are recorded in the
[active work item](../backlog/wi-vgpu-talos-compatibility-spike.md).

The subsequent native read-only mdev-only plan also passes, with original VM and
protected input bytes unchanged (`mdev-readonly-native-plan-health-boundary.json`).
Plan success is not attachment or reserved capacity. The locked provider's
`hostpci` update path and the actual plan's `reboot_after_update=true` require a
provider-managed shutdown/start; its shutdown can force-stop after the existing
timeout. Authorize that disruption separately, recheck fresh scope/health and
mapping/profile/capacity, preserve pre-state/config snapshots, then apply only the
pinned plan. Do not add a redundant cold-reboot helper. Require changed boot ID,
unchanged original disks/cluster identity, actual guest NVIDIA PCI/driver evidence
and full native health before any separately guarded final-toolkit upgrade.

Post-apply state evidence must distinguish configuration from derived output.
A changed `mac_addresses` aggregate may be reconciled only when the locked schema
marks it optional/computed, the complete original saved resource expression map
omits it, the configured original NIC is unchanged and that NIC remains in the
aggregate. Bind the complete resource configuration to a canonical fingerprint
captured from the original immutable plan with pinned local OpenTofu. Supply the
expected fingerprint from protected operator metadata outside the untrusted
state/config JSON; an empty, truncated or substituted expressions dictionary is
not absence proof. Applied and planned mdev must both match the preserved original
handoff profile. The preserved pre-attachment state must contain an explicitly
empty `hostpci` list (`[]`); missing, null or other types do not establish absence.
Keep every original VM-config line in the preservation comparison so a prior PCI
line cannot silently disappear. Explicit MAC configuration changes, other optional/computed changes,
real NIC/disk/boot/VM/lineage drift or a different mdev must still fail. Preserve
failed attempts and missing receipts as recorded; use a separate read-only
reconciliation receipt and fresh NVIDIA PCI/proc-driver plus full native health
proof, never another apply/restart or a broad state refresh to repair evidence.
Bind the exact consumed before-state and VM-config snapshot paths to their
original protected evidence names and dedicated historical hashes. Require private
regular nonsymlink single-link files, consume only validated bytes, then recheck
those same bindings after proof. A hash for a different named snapshot is not a
substitute. Compare the complete eight-field PCI representation across the original
plan, initialized state and native VM configuration; reject missing, extra,
ambiguous or mismatched options. For the locked provider 0.114.0 only, known unset
optional booleans expand to false and unset strings to empty strings. Proxmox's
omitted ROMBAR defaults true, so omission is not equivalent to the provider's
unset/false value. Do not invent values for unknown plans or new provider versions.
Require successful HTTP 200 NetBox discovery with a valid result list before the
explicit original-target fallback; errors do not prove zero exact active matches.
Native launch acceptance is not proof of completion: preserve distinct actual
worker/verifier exits, outcome and private receipt checks. Any observation or
receipt-validation exception must reset acceptance to false. Record the native
worker exit exclusively so a late link cannot overwrite protected inputs; retain
all markers and never relaunch completed work to repair a receipt.

The protected forks must implement the bounded `vgpu-kernel`, `vgpu-extension`,
and `vgpu-imager` make targets documented in
[`talos/vgpu-extension/README.md`](../talos/vgpu-extension/README.md). It still
requires a disposable mediated-device VM proof and Flux device-plugin/workload
validation. See
[self-supported vGPU architecture](self-supported-vgpu-architecture.md) for the ownership and
instrumentation model.

## Approved disposable DHCP-backed Plex proof

For the active disposable proof only, the operator replaced the not-yet-deployed
MetalLB plan with kube-vip DHCP. Keep historical false MetalLB results unchanged;
change the prospective acceptance gate only at an explicitly recorded scope
amendment, without changing historical task inputs during same-run replay. Do not
mark either load-balancer implementation passed merely because scope changed.
The static address proposal remains unapproved; DHCP acquisition alone is not
proof of enduring exclusive address ownership.

Before a live DHCP request or cluster mutation, pin upstream source and image,
validate lease-lifecycle feasibility, perform focused offline checks and a
public-only independent review, then use the existing guarded apply boundaries.
The documented experimental DHCP behavior must prove acquisition, renewal,
fail-closed expiry/reacquisition, collision avoidance and stable restart identity.
Stop on an unsupported lifecycle rather than adding an unapproved helper daemon
or claiming an expired lease remains reserved. Neither a source review nor one
successful DHCP acknowledgment satisfies these native gates.

Keep the original VM/NIC/disks/kernel, effective module-signature enforcement,
Talos configuration and node taints unchanged. Only scoped guest macvlan/network
capabilities are authorized after validation; do not expand Proxmox-host
privileges, reuse an unowned interface, enable UPnP/tunnels/firewall workarounds,
or write router/IPAM settings. Preserve owned retained static 10Gi Plex storage
and separate read-only Flux credentials. Fresh original-NIC QEMU discovery,
explicit private kubeconfig validation and strict health remain required before
apply. This proof-specific exception does not change other clusters' load-balancer
defaults or imply Flux/Plex/GPU/transcoding/idempotence acceptance.
