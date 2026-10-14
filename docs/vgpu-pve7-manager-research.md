# NVIDIA vGPU Manager research: PVE 7 versus kernel `7.0.14-19-pve`

## Scope and terminology

**Verified fact:** `7.0.14-19-pve` is a *Linux kernel package version*, not a Proxmox VE 7 release. The upstream Proxmox kernel changelog calls it `proxmox-kernel-7.0 (7.0.14-19)` for Debian trixie. [Proxmox kernel changelog](https://github.com/proxmox/pve-kernel/blob/master/debian/changelog)  In contrast, the public Proxmox vGPU table labels the older PVE 7 rows with 5.15 and 6.2 kernels, and labels its 7.0-kernel rows PVE 9.x. [Proxmox vGPU guide](https://pve.proxmox.com/wiki/NVIDIA_vGPU_on_Proxmox_VE_7.x)

This distinction matters: a Manager validated for **PVE 7.x** is not evidence of compatibility with kernel **7.0.14-19-pve**. “Not publicly validated” below means that no matching entry was found in the cited public matrix; it does **not** by itself prove the combination cannot work.

## Verified public validation

### PVE 7.x combinations

The Proxmox-maintained guide has these historical **tested** PVE 7 combinations:

| PVE manager | Kernel | vGPU branch | NVIDIA vGPU Manager / host driver |
|---|---:|---:|---:|
| 7.2-7 | `5.15.39-2-pve` | 14.1 | `510.73.06` |
| 7.2-7 | `5.15.39-2-pve` | 14.2 | `510.85.03` |
| 7.4-3 | `5.15.107-2-pve` | 15.2 | `525.105.14` |
| 7.4-17 | `6.2.16-20-bpo11-pve` | 16.0 | `535.54.06` |

**Verified fact:** Proxmox explicitly classifies this block as “Older, now outdated, tested versions.” [Proxmox vGPU guide](https://pve.proxmox.com/wiki/NVIDIA_vGPU_on_Proxmox_VE_7.x)  This is the strongest public validation found for PVE 7, but it is a Proxmox test record rather than a current-support commitment.

**Verified fact:** NVIDIA did not add Proxmox VE to its generic Linux/KVM vGPU support materials until vGPU 18.0. [NVIDIA vGPU 18.0 What’s New](https://docs.nvidia.com/vgpu/18.0/whats-new-vgpu/index.html)  Therefore, the 14.x–16.x PVE 7 rows are **not evidence of NVIDIA public support for PVE 7**. They are historical Proxmox-tested combinations. This is a support-position caveat, not a claim that they are technically impossible.

### Kernel 7.0.x combinations

**Verified fact:** The current Proxmox table records these newer tested combinations:

| PVE manager | Kernel | vGPU branch | NVIDIA host driver |
|---|---:|---:|---:|
| 9.2.2 | `7.0.2-6-pve` | 19.5 | `580.159.01` |
| 9.2.10 | `7.0.14-12-pve` | 20.2 | `595.91.04` |

Source: [Proxmox vGPU guide](https://pve.proxmox.com/wiki/NVIDIA_vGPU_on_Proxmox_VE_7.x).

**Verified absence / not unsupported:** no public Proxmox table entry was found for the exact observed `7.0.14-19-pve`. The upstream kernel changelog contains that version, but a kernel changelog is not a vGPU qualification matrix. [Proxmox kernel changelog](https://github.com/proxmox/pve-kernel/blob/master/debian/changelog)  Do not extrapolate the `7.0.14-12-pve` / Manager `595.91.04` entry to `7.0.14-19-pve`.

## Patch options and their limits

Unlocking consumer hardware is community, self-supported work and may conflict with NVIDIA licensing/support terms. It is not part of the safe supported path below.

### Existing repository role: post-install DKMS-tree patch

**Verified local behavior:** [`roles/proxmox_vgpu_unlock/tasks/main.yml`](../roles/proxmox_vgpu_unlock/tasks/main.yml) requires an existing `/usr/src/nvidia-<version>/nvidia/` tree containing `os-interface.c` and `nvidia.Kbuild`. It then:

1. inserts `vgpu_unlock_hooks.c` into `os-interface.c` and `kern.ld` into `nvidia.Kbuild`;
2. removes and reinstalls the `nvidia/<version>` DKMS module; and
3. replaces the two vGPU service `ExecStart` commands with the `vgpu_unlock` wrapper.

It therefore **patches the installed DKMS source after Manager installation**; it neither patches nor repacks an NVIDIA `.run` installer. The guard requires an exact NVIDIA DKMS version, a typed confirmation, and an approved reboot. [`guard.yml`](../roles/proxmox_vgpu_unlock/tasks/guard.yml)

**Do not run this role before Manager installation.** It deliberately fails if that installed DKMS tree is absent. Correct sequencing, if an explicitly accepted lab-only unlock is ever used, is: install the selected Manager successfully first, confirm its actual DKMS version, then evaluate a patch compatible with that exact Manager/kernel/GPU. This is sequencing analysis, **not** a recommendation to apply the role.

**Verified local integrity pin (not an NVIDIA-published checksum):** the role downloads this upstream source archive with Ansible `get_url` checksum enforcement:

- project: [DualCoder/vgpu_unlock](https://github.com/DualCoder/vgpu_unlock)
- revision: `f432ffc8b7ed245df8858e9b38000d3b8f0352f4` ([commit](https://github.com/DualCoder/vgpu_unlock/commit/f432ffc8b7ed245df8858e9b38000d3b8f0352f4))
- archive: `https://github.com/DualCoder/vgpu_unlock/archive/f432ffc8b7ed245df8858e9b38000d3b8f0352f4.tar.gz`
- configured SHA-256: `07f2f6d847867b7994b465d245176aee2bb649dcbb92badf65372be0cc22aaaf`

Source: [`roles/proxmox_vgpu_unlock/defaults/main.yml`](../roles/proxmox_vgpu_unlock/defaults/main.yml). The configured digest is verifiable by downloading that immutable revision and hashing it locally; no vendor-published digest for either the archive or the NVIDIA Manager was found. The role’s README correctly calls the workflow self-supported. [`roles/proxmox_vgpu_unlock/README.md`](../roles/proxmox_vgpu_unlock/README.md)

**Compatibility caveat:** upstream DualCoder documentation says the mechanism requires a GRID vGPU driver installed as DKMS and directs modifications to `/usr/src/nvidia-<version>`; it warns the tool may not work out of the box and limits its design to certain GPU generations. [DualCoder README](https://github.com/DualCoder/vgpu_unlock)  It does not provide a public compatibility guarantee for any of the four PVE 7 Manager versions, much less `7.0.14-19-pve`.

### Community installer-patching project

**Verified fact:** [VGPU-Community-Drivers/vGPU-Unlock-patcher](https://github.com/VGPU-Community-Drivers/vGPU-Unlock-patcher) is a separate community project. Its README instructs the operator to obtain the original matching vGPU-KVM `.run`, run `patch.sh vgpu-kvm` (its stated Proxmox/secondary-GPU mode), and install from the produced `*-patched` directory with `./nvidia-installer --dkms`. It also documents `--repack` as an optional way to create a patched `.run`.

Thus it normally patches an **extracted installer tree before installation**; it can optionally repack a `.run`. This is materially different from this repository’s `proxmox_vgpu_unlock` post-DKMS workflow. The project includes relevant-looking files such as `vgpu-kvm-nvidia-535.54-compat.patch`, but that filename alone is not a validation of Manager `535.54.06`, PVE 7.4-17, a particular GPU, or a later kernel.

**Unverified / no safe pin selected:** this research did not establish a release revision plus SHA-256 of that community patcher which is documented by its maintainers as compatible with any PVE 7 table row or with `7.0.14-19-pve`. Do not substitute a branch name, a patch filename, or a community report for that evidence. If a lab exception is approved, pin a reviewed commit and independently record the archive hash *before* use; do not reuse the DualCoder archive hash for this unrelated project.

### NVIDIA Manager artifact hashes

**Missing public evidence:** NVIDIA vGPU Manager downloads are entitlement-controlled. No authoritative public SHA-256 for `510.73.06`, `510.85.03`, `525.105.14`, `535.54.06`, or `595.91.04` KVM `.run` artifacts was found. Obtain the artifact from NVIDIA, calculate its local SHA-256, preserve the protected acquisition record, and supply that digest to the host role. Do not invent a digest from a filename or third-party mirror.

## Existing `proxmox_vgpu_host` role

**Verified local behavior:** [`roles/proxmox_vgpu_host`](../roles/proxmox_vgpu_host/) is the correct installation-stage role. It is default-disabled; on explicit approval it configures IOMMU/VFIO and Nouveau handling, reboots if required, installs matching headers, stages an operator-supplied Manager artifact mode `0600`, verifies its SHA-256 twice, and runs:

```text
/opt/proxmox-vgpu/nvidia-vgpu-manager.run --dkms -m=kernel --ui=none --no-questions
```

It records a marker after success and requests a final reboot. It does not create mediated devices. Sources: [`tasks/main.yml`](../roles/proxmox_vgpu_host/tasks/main.yml), [`tasks/guard.yml`](../roles/proxmox_vgpu_host/tasks/guard.yml), and [role README](../roles/proxmox_vgpu_host/README.md).

**Caveat:** its defaults still name `pve-headers-{{ ansible_facts['kernel'] }}`, though its tasks first prefer `proxmox-headers-<running-kernel>` and fall back to `pve-headers-<running-kernel>`. The task behavior is the operative installation path. The role validates artifact integrity, but it cannot turn an unvalidated Manager/kernel pairing into a validated one.

## Recommendation: safest path

1. **Do not deploy a vGPU Manager on `7.0.14-19-pve` based on the nearby `7.0.14-12-pve` row.** There is no public exact validation found. Treat it as unvalidated, not categorically unsupported.
2. For a supported production outcome, use a currently supported Proxmox/NVIDIA pairing listed in the current vendor documentation, supported NVIDIA hardware, licensed vGPU software, and the matching artifact/guest driver. NVIDIA’s public Proxmox support begins with vGPU 18.0; PVE 7/branches 14–16 are historical paths only.
3. If PVE 7 must be retained for a bounded legacy lab, the lowest-risk historical choice is to boot an **exact** published PVE 7 kernel and use its corresponding Manager from the table—prefer `PVE 7.4-17` + `6.2.16-20-bpo11-pve` + `535.54.06` only because it is the newest of the listed PVE 7 rows. This is a **researcher inference from the table**, not a claim of current vendor support. Use `proxmox_vgpu_host` for that Manager installation.
4. Do **not** apply `proxmox_vgpu_unlock` before the Manager exists. Prefer no unlock at all. If a consumer-GPU lab exception is deliberately accepted, first preserve the working Manager/DKMS state and then assess an exact-version patch in a disposable test host; neither cited community project establishes compatibility with `7.0.14-19-pve`.

## Contradictions and residual uncertainty

- **Apparent naming contradiction resolved:** “PVE 7” and “kernel 7.0” refer to different version axes. The Proxmox table itself demonstrates this by placing PVE 7 on 5.15/6.2 and PVE 9 on 7.0 kernels.
- **No contradiction found** between the local unlock role and DualCoder’s documented post-install DKMS method; the role implements that method with stronger local pinning/guards.
- **Unresolved:** public documentation did not yield exact PVE/kernel/Manager qualification for `7.0.14-19-pve`, a vendor checksum for the proprietary Manager artifacts, or a reviewed community patch revision/hash certified for any candidate. These are blocking gaps for a reproducible validated deployment.

## Source quality

- **Kept:** [Proxmox NVIDIA vGPU guide](https://pve.proxmox.com/wiki/NVIDIA_vGPU_on_Proxmox_VE_7.x) — primary project table for PVE/Kernel/Manager tested combinations.
- **Kept:** [NVIDIA vGPU 18.0 What’s New](https://docs.nvidia.com/vgpu/18.0/whats-new-vgpu/index.html) and [support matrix](https://docs.nvidia.com/vgpu/18.0/product-support-matrix/index.html) — primary NVIDIA statement of Proxmox support starting in 18.0.
- **Kept:** [Proxmox kernel changelog](https://github.com/proxmox/pve-kernel/blob/master/debian/changelog) — upstream record for the observed kernel package naming.
- **Kept, community only:** [DualCoder/vgpu_unlock](https://github.com/DualCoder/vgpu_unlock) and [VGPU-Unlock-patcher](https://github.com/VGPU-Community-Drivers/vGPU-Unlock-patcher) — direct project documentation for patch mechanics, not vendor compatibility evidence.
- **Deprioritized:** forum posts and third-party installer guides — useful discovery aids but not evidence of public validation or safe artifact provenance.
