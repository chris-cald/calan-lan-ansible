# Talos vGPU custom-kernel builder

A GRID/vGPU driver is an out-of-tree Talos kernel module. Talos accepts it only
when it is signed by the same custom kernel build. This protected builder
therefore consumes pinned Talos and Sidero extensions **protected forks** that
implement these make targets:

- `vgpu-kernel` — build and push the custom signed kernel;
- `vgpu-extension` — build and push the signed GRID/vGPU system extension; and
- `vgpu-imager` — build and push bootstrap and final installers using that
  same kernel and GRID extension.

The protected manifest must explicitly pin `kernel_package_image` to an OCI
`@sha256:` digest. The wrapper passes it as `PKG_KERNEL` to every target; never
fall back to the upstream stock kernel, whose trusted key may not match GRID.
The native imager consumes amd64 and arm64 package assets and their
`/usr/share/spdx/kernel.spdx.json` metadata. Verify the amd64 kernel's embedded
certificate against the actual GRID module signature and preserve effective
`module.sig_enforce=1` enforcement; matching version/vermagic alone is not proof.

Each target receives `REGISTRY`, `PUSH=true`, `PLATFORM=linux/amd64`, `PKG_KERNEL`,
`VGPU_DRIVER_PATH`, `VGPU_DRIVER_SHA256`, and `BUILD_RESULT_PATH`. The
`vgpu-extension` target must consume that local GRID `.run` file directly and
publish a custom GRID/vGPU extension image; the builder rejects output records
that point back at the public `nonfree-kmod-nvidia-*` or
`nvidia-open-gpu-kernel-modules-*` extensions. The final target must write JSON
at `BUILD_RESULT_PATH` containing immutable `kernel_image`, `extension_image`,
`bootstrap_installer_image`, and final `installer_image` OCI references using
`@sha256:` digests. Bootstrap and final digests must differ. It must also write
`build_contract` with `platform: linux/amd64`, final `required_extensions`
(`siderolabs/qemu-guest-agent` and `nvidia-container-toolkit`),
`bootstrap_required_extensions` containing only `grid-kmod-nvidia` and
`siderolabs/qemu-guest-agent`, and shared serial console arguments (`console=tty0`,
`console=ttyS0,115200`). The controller rejects artifacts without this staged
boot contract before VM provisioning.

Keep the GPU toolkit out of bootstrap: its CDI/persistence services wait for
NVIDIA driver initialization, which cannot finish before mediated-device
attachment. Preserve full native Talos health and authenticated disk-only cold
boot before attaching mdev; only then upgrade to the final toolkit image and
require full native health again. Do not bypass readiness to break that cycle.

The least-risky GRID route may reuse a caller-supplied immutable GRID
extension image after verifying its digest reference through the registry. This
is profile-independent: host mediated-device profile selection does not change
the Talos guest driver. Without that image, the protected extensions fork must
stage `VGPU_DRIVER_PATH` and build the GRID module package. Do not run a full
Talos kernel-tree `make LLVM=1 -j$(nproc) modules` just to manufacture
`Module.symvers`.

The flat protected manifest retains `guest_driver_artifact_sha256` and
`nvenc_patch_enabled`, validated by
`tests/validate_vgpu_compatibility_manifest.py`, and adds:

```yaml
talos_source_url: https://git.example.invalid/platform/talos.git
talos_source_revision: 40_HEX_GIT_COMMIT
extensions_source_url: https://git.example.invalid/platform/extensions.git
extensions_source_revision: 40_HEX_GIT_COMMIT
builder_workspace: /protected/talos-vgpu-builder
builder_registry: registry.example.invalid/calan
build_result_path: /protected/talos-vgpu-builder/result.json
extension_output_path: /protected/talos-vgpu-extension.json
# Optional: skips the extensions-fork build target.
grid_extension_image: ghcr.io/owner/grid-kmod-nvidia@sha256:IMAGE_DIGEST
# Required immutable native kernel package with the approved signing identity:
kernel_package_image: ghcr.io/owner/kernel-package@sha256:IMAGE_DIGEST
```

Build only on the protected builder. On macOS, install Homebrew GNU make
(`gmake`); Apple’s bundled GNU Make 3.81 cannot parse the upstream extensions
v1.14 Makefile. The builder selects `gmake` automatically on macOS.

```sh
python3 talos/vgpu-extension/build.py /absolute/path/vgpu-compatibility.yml
```

Use `--dry-run` to print the bounded Git and make commands. The builder checks
the guest-driver SHA-256, checks out the exact Talos commit (and extensions
commit when building it), requires immutable output references, verifies them
through the builder's Podman registry auth,
and records the result outside Git. When NVENC is enabled, it downloads the
HTTPS patch, verifies its declared SHA-256, and passes its path, digest, and
revision to the protected fork. It never builds on a Talos node.

## Disposable Talos lifecycle

Controller-side registry login proves artifact availability only; it does not
supply Talos with image-pull authentication. A private installer requires an
operator-approved, dedicated pull-only credential in protected Talos registry
configuration. Supply `--registry-auth-file` (or `VGPU_REGISTRY_AUTH_FILE`) as
an absolute, outside-checkout, mode-0600 JSON `RegistryAuthConfig` document with
exactly `apiVersion: v1alpha1`, `kind: RegistryAuthConfig`, `name` matching the
installer registry, and nonempty `username`/`password` fields. The helper appends
this native document to the generated private machine config without flattening
`UnattendedInstallConfig`; it never puts credential values in command arguments
or stdout. A dry run validates the file but does not change configuration.
Existing-cluster join configs must already contain their own registry auth;
combining a join config with this input is rejected rather than editing it.
Stop before installation when required access has not been supplied.
Never copy builder credentials into the guest or make artifacts public without
explicit authority. A successful ISO maintenance boot does not prove the
installed custom image: firmware can fall back to the attached installer media.

The custom installer must also include the official
`siderolabs/qemu-guest-agent` extension. `tofu/vgpu-test` enables the Proxmox
agent and exports its DHCP address only through that guest agent.

After OpenTofu creates the disposable VM, create its protected run record.
The default is a dry run; guest mutation requires the typed confirmation:

```sh
python3 talos/vgpu-extension/provision.py \
  --tofu-state /protected/vgpu-test.tfstate \
  --run-directory /protected/vgpu-test-run \
  --build-record /protected/talos-vgpu-extension.json

python3 talos/vgpu-extension/provision.py \
  --tofu-state /protected/vgpu-test.tfstate \
  --run-directory /protected/vgpu-test-run \
  --build-record /protected/talos-vgpu-extension.json \
  --apply \
  --confirmation apply-disposable-vgpu-talos
```

With no join inputs, the helper uses the one DHCP IPv4 address reported by the
agent, creates `secrets.yaml` only when it is absent (or accepts a protected
`--secrets /path/to/secrets.yaml` input), generates a one-node Talos
configuration using the immutable installer, bootstraps it, fetches a
kubeconfig, and writes `vgpu-e2e.env` with mode `0600`. Native kubeconfig export
receives the protected run **directory**; the recorded `KUBECONFIG` names its
regular `kubeconfig` file, not a directory or an empty/ambient context.

To join a supplied cluster, provide its protected control-plane machine config
and matching client `talosconfig`; the helper never generates replacement
cluster secrets for this path:

```sh
python3 talos/vgpu-extension/provision.py \
  --tofu-state /protected/vgpu-test.tfstate \
  --run-directory /protected/vgpu-test-run \
  --build-record /protected/talos-vgpu-extension.json \
  --join-machine-config /protected/existing-cluster-controlplane.yaml \
  --talosconfig /protected/existing-cluster.talosconfig \
  --apply \
  --confirmation apply-disposable-vgpu-talos
```

The join machine config must already use DHCP and the existing cluster's
secrets. The helper fails rather than guessing among multiple DHCP addresses
or Kubernetes nodes. Source the generated run record only after it completes:

```sh
source /protected/vgpu-test-run/vgpu-e2e.env
```
