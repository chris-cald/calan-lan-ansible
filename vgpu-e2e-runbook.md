1. Protected controller setup

```sh
  set -euo pipefail
  set +x

  cd /Users/macos/dev/infra/homelab/lan/calan/ansible
  install -m 600 vgpu-e2e.example.env /protected/vgpu-e2e.env
  # Edit /protected/vgpu-e2e.env: inventory, role-vars files, manifest,
  # tfvars, SSH alias, and optional Flux bootstrap credentials.
  source /protected/vgpu-e2e.env

  # Required before Ansible can use an encrypted SSH private key without a TTY.
  ssh-add ~/.ssh/id_ed25519

  mkdir -p "$VGPU_PRIVATE_DIR"
```

Keep the protected copy outside Git. It supplies only operator-owned inputs; do not manually populate the generated fields at its end. Ansible cannot safely prompt for a private-key passphrase; the wrapper verifies Ansible SSH connectivity before any guarded host mutation and directs the operator to `ssh-add` if it fails.

To avoid repeated become prompts, set `VGPU_E2E_BECOME_PASSWORD_FILE` to an executable outside the checkout that writes only the password. For macOS Keychain, its body can be `exec security find-generic-password -a "$USER" -s calan-ansible-become -w`; the wrapper verifies it with a read-only Ansible command before mutation.

NetBox discovery and the protected fallback both produce a private, one-host inventory before any guarded playbook runs. Discovery fails if it cannot identify exactly one matching host; it never applies the vGPU playbook to every inventory host.

2. Offline gates and immutable Talos build

[Local controller]

```sh
  python3 tests/validate_vgpu_compatibility_manifest.py "$VGPU_COMPAT_MANIFEST"
  python3 talos/vgpu-extension/build.py --dry-run "$VGPU_COMPAT_MANIFEST"
  python3 talos/vgpu-extension/build.py "$VGPU_COMPAT_MANIFEST"
```

Success:
- Compatibility validation passes.
- Build record at $VGPU_BUILD_RECORD contains immutable installer, kernel, and extension digests.
- The Talos template selected in $VGPU_TFVARS must use that installer and include siderolabs/qemu-guest-agent.

3. Prepare Proxmox host and mdev

[Proxmox via guarded Ansible — live host mutations]

The E2E wrapper skips the self-supported DualCoder unlock by default. Request
it with `--apply-unlock`; declining its prompt continues bootstrap. The unlock
runs only after a successful Manager/DKMS installation and is not validated for
every Manager or consumer GPU.

Run these as separate phases; each required variables file stays protected.

```sh
  ansible-playbook -i "$PROXMOX_VGPU_INVENTORY" playbooks/proxmox-vgpu.yml \
    -e "proxmox_vgpu_inventory=$PROXMOX_VGPU_INVENTORY" \
    -e @"$PROXMOX_VGPU_HOST_VARS" \
    -e proxmox_vgpu_host_apply=true \
    -e proxmox_vgpu_host_reboot=true \
    -e proxmox_vgpu_host_confirmation=apply-proxmox-vgpu-host

  ansible-playbook -i "$PROXMOX_VGPU_INVENTORY" playbooks/proxmox-vgpu.yml \
    -e "proxmox_vgpu_inventory=$PROXMOX_VGPU_INVENTORY" \
    -e @"$PROXMOX_VGPU_UNLOCK_VARS" \
    -e proxmox_vgpu_unlock_apply=true \
    -e proxmox_vgpu_unlock_reboot=true \
    -e proxmox_vgpu_unlock_confirmation=apply-proxmox-vgpu-unlock

  ansible-playbook -i "$PROXMOX_VGPU_INVENTORY" playbooks/proxmox-vgpu.yml \
    -e "proxmox_vgpu_inventory=$PROXMOX_VGPU_INVENTORY" \
    -e @"$PROXMOX_VGPU_MDEV_VARS" \
    -e proxmox_vgpu_mdev_apply=true \
    -e proxmox_vgpu_mdev_confirmation=apply-proxmox-vgpu-mdev
```

Validate:

```sh
  ssh "$PROXMOX_SSH_TARGET" '
    cat /proc/cmdline
    systemctl is-active nvidia-vgpud nvidia-vgpu-mgr
    mdevctl types
    mdevctl list --defined
  '
```

Success: IOMMU enabled, both NVIDIA services active, and the selected mdev exists.

4. Create the disposable VM

[Tofu / Proxmox — live VM creation]

$VGPU_TFVARS must include the typed confirmation apply-disposable-vgpu-test.

```sh
  tofu -chdir="$REPO/tofu/vgpu-test" init -backend=false -input=false
  tofu -chdir="$REPO/tofu/vgpu-test" validate

  # The clean installer VM must boot without a mediated device first.
  tofu -chdir="$REPO/tofu/vgpu-test" plan \
    -state="$VGPU_TOFU_STATE" \
    -var-file="$VGPU_TFVARS" \
    -var="vgpu_mdev_attach=false" \
    -var="vgpu_installed_disk_boot=false" \
    -out="$VGPU_TOFU_PLAN"

  tofu -chdir="$REPO/tofu/vgpu-test" apply \
    -state="$VGPU_TOFU_STATE" \
    "$VGPU_TOFU_PLAN"

  tofu -chdir="$REPO/tofu/vgpu-test" output \
    -state="$VGPU_TOFU_STATE" vgpu_test
```

Success: the non-secret output contains VM, mdev profile, PCI, Proxmox node, and exactly one usable DHCP IPv4 address. The QEMU guest agent provides that address; no mdev is attached in this phase.

5. Provision Talos and generate the run record

[Talos lifecycle]

New generated configurations select the distinct immutable bootstrap installer
(kernel, GRID and QEMU agent, without toolkit). An already installed guest must
use the [state-preserving upgrade mode](talos/vgpu-extension/README.md#state-preserving-installed-node-upgrades),
not repeat the new-cluster/join/installation steps below. Neither mode may skip
full native health to attach mdev early.

Before configuration, prove the installer maintenance API without applying config:

```sh
  python3 talos/vgpu-extension/provision.py \
    --tofu-state "$VGPU_TOFU_STATE" \
    --run-directory "$VGPU_RUN_DIRECTORY" \
    --build-record "$VGPU_BUILD_RECORD" \
    --apply --verify-maintenance-api
```

First dry-run:

```sh
  python3 talos/vgpu-extension/provision.py \
    --tofu-state "$VGPU_TOFU_STATE" \
    --run-directory "$VGPU_RUN_DIRECTORY" \
    --build-record "$VGPU_BUILD_RECORD"
```

### New one-node Talos cluster

```sh
  python3 talos/vgpu-extension/provision.py \
    --tofu-state "$VGPU_TOFU_STATE" \
    --run-directory "$VGPU_RUN_DIRECTORY" \
    --build-record "$VGPU_BUILD_RECORD" \
    --apply \
    --confirmation apply-disposable-vgpu-talos
```

### Join an existing Talos cluster

```sh
  python3 talos/vgpu-extension/provision.py \
    --tofu-state "$VGPU_TOFU_STATE" \
    --run-directory "$VGPU_RUN_DIRECTORY" \
    --build-record "$VGPU_BUILD_RECORD" \
    --join-machine-config "$VGPU_JOIN_MACHINE_CONFIG" \
    --talosconfig "$TALOSCONFIG" \
    --apply \
    --confirmation apply-disposable-vgpu-talos
```

Use only the generated values after validation. The guarded script parses the
record's `KUBECONFIG` before sourcing/exporting it: one nonempty absolute path to
a readable, nonempty private regular file outside Git, with no symlink, path
list, ambient fallback or chmod repair. Do not manually source an unchecked
record. The following read-only checks assume that validated scope:

```sh
  talosctl --talosconfig "$TALOSCONFIG" \
    --endpoints "$TALOS_ENDPOINT" \
    --nodes "$TALOS_NODE" health --wait-timeout=10m

  talosctl --talosconfig "$TALOSCONFIG" \
    --nodes "$TALOS_NODE" get extensions

```

Only after authenticated installation and full bootstrap health, the wrapper
plans `-var="vgpu_installed_disk_boot=true"` with `vgpu_mdev_attach=false` into
`${VGPU_TOFU_PLAN}.disk-boot`. Its default `false` omits the boot-order override;
`true` selects only `scsi0`. Inspect this saved in-place plan and reject VM
replacement, clone, disk or unrelated changes. The wrapper requires a separate
confirmation before applying it and cold rebooting through the existing bounded
helper; do not re-run initial creation/configuration/bootstrap for recovery.

Independently prove authenticated disk-only boot before attaching the selected
profile. The public `--verify-installed-disk-boot` mode requires the existing
nonempty private regular nonsymlink client and explicit hypervisor target before
any probes, then refreshes QEMU-agent discovery and checks `qm-get-config` before
health. It rejects fallback orders such as `scsi0;ide2`, missing/duplicate boot
entries, missing/duplicate/empty/`none` `scsi0` volumes and CD-ROM media. This
read-only verifier does not reboot or attest the cold boot itself. Real cold-boot
evidence is still required, not merely a Ready node or a successful health call.

Only after that gate, re-plan with `-var="vgpu_mdev_attach=true"` and
`-var="vgpu_installed_disk_boot=true"`, apply and cold reboot. Require full native bootstrap health and initialized NVIDIA driver
before the final toolkit upgrade:

```sh
  python3 talos/vgpu-extension/provision.py \
    --tofu-state "$VGPU_TOFU_STATE" \
    --run-directory "$VGPU_RUN_DIRECTORY" \
    --build-record "$VGPU_BUILD_RECORD" \
    --talosconfig "$TALOSCONFIG" \
    --proxmox-ssh-target "$PROXMOX_SSH_TARGET" \
    --upgrade-installer final \
    --apply --confirmation apply-disposable-vgpu-talos
```

Inspect the dry run without apply/confirmation flags first. The helper checks
pre-health/driver, upgrades without replacing cluster configuration or secrets,
then requires the same QEMU address, authenticated version and full native
health. Only then proceed to Flux. Private success receipts are published
atomically without following destination aliases; they do not establish
rollback or idempotence. `vgpu-e2e.env` is mode `0600`; zero or multiple usable
QEMU-agent addresses remain fail-closed.

6. Bootstrap/reconcile Flux and run the two-pod proof

[Flux / Kubernetes]

If Flux is already bootstrapped, skip bootstrap. Otherwise:

```sh
  flux bootstrap git \
    --url="$FLUX_GIT_URL" \
    --branch="$FLUX_GIT_BRANCH" \
    --path=kubernetes/clusters/talos \
    --private-key-file="$FLUX_GIT_PRIVATE_KEY_FILE"
```

Label only the generated test node:

```sh
  kubectl label node "$K8S_NODE" "$VGPU_NODE_LABEL" --overwrite
  test "$(kubectl get nodes -l "$VGPU_NODE_LABEL" --no-headers | wc -l | tr -d ' ')" = 1
```

Reconcile:

```sh
  flux reconcile source git "$FLUX_SOURCE_NAME" -n "$FLUX_NAMESPACE"
  flux wait --for=condition=ready gitrepositories "$FLUX_SOURCE_NAME" -n "$FLUX_NAMESPACE" --timeout=5m
  kubectl apply -f kubernetes/clusters/talos/tests/vgpu-flux.yaml

  flux resume kustomization "$VGPU_FLUX_KUSTOMIZATION" -n "$FLUX_NAMESPACE"
  flux reconcile kustomization "$VGPU_FLUX_KUSTOMIZATION" \
    -n "$FLUX_NAMESPACE" --with-source
```

Validate:

```sh
  kubectl -n "$VGPU_NAMESPACE" rollout status daemonset/nvidia-device-plugin --timeout=5m

  kubectl get node "$K8S_NODE" \
    -o jsonpath='{.status.allocatable.nvidia\.com/gpu}{"\n"}'

  kubectl -n "$VGPU_NAMESPACE" wait --for=condition=complete job/gpu-smoke --timeout=5m
  kubectl -n "$VGPU_NAMESPACE" get pods -o wide
  kubectl -n "$VGPU_NAMESPACE" logs job/gpu-smoke
```

Success:
- Node allocatable GPU count is 1.
- Exactly two pods exist before the Job’s 600-second TTL:
    - nvidia-device-plugin-*: Running
    - gpu-smoke-*: Completed
- Smoke logs show GPU name and driver version.

The tracked Flux workload proves device visibility via nvidia-smi; it is not a CUDA compute kernel. Add a temporary CUDA Job only if compute proof is needed. It also does not prove Plex GPU allocation or actual NVIDIA hardware transcoding; those remain separate required runtime gates.

7. Verify MetalLB and consume the Plex claim

After the GPU smoke proof, reconcile `metallb-release`, `metallb-config`, and `plex`; wait for each Flux Kustomization. Apply `kubernetes/clusters/talos/tests/metallb-loadbalancer.yaml` and run `scripts/verify_metallb_allocation.py` with the protected NetBox-reserved CIDR. Only then run `scripts/plex_claim.py --apply --confirmation consume-plex-claim-after-platform-gates` with a protected claim file. It restarts Plex, waits for rollout, then deletes both the Kubernetes Secret and claim file on success or failure.

Success: MetalLB allocated one address inside the reserved pool; Plex has started with the claim and neither claim source nor Secret remains.

8. Failure checks

```sh
  # Flux
  flux get all -n "$FLUX_NAMESPACE"
  kubectl -n "$FLUX_NAMESPACE" describe kustomization "$VGPU_FLUX_KUSTOMIZATION"

  # Scheduling / device plugin
  kubectl -n "$VGPU_NAMESPACE" get pods -o wide
  kubectl -n "$VGPU_NAMESPACE" logs daemonset/nvidia-device-plugin --tail=100
  kubectl describe node "$K8S_NODE"

  # Proxmox host
  ssh "$PROXMOX_SSH_TARGET" '
    sudo -n journalctl -u nvidia-vgpud -u nvidia-vgpu-mgr -b --no-pager | tail -100
    sudo -n mdevctl types
    sudo -n mdevctl list --defined
  '
```

Stop on a failed checkpoint; an upgrade may already have completed even if a later health or receipt step fails. No automatic rollback is implemented. Restore a disposable VM snapshot only when a protected operator checkpoint was actually recorded and authorized; otherwise preserve state and diagnose without reinstall/reset/rebootstrap. Host rollback remains a separately protected manual operation.