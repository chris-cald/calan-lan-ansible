# Proxmox vGPU host

Bootstraps a vanilla Proxmox host for the self-supported vGPU lab path:
IOMMU, VFIO, prerequisites, and a SHA-256-verified NVIDIA vGPU Manager.
The separate `proxmox_vgpu_unlock` role applies the pinned unlock workflow.

It discovers PCI devices by default. On apply, the Manager is staged mode
`0600`, SHA-256 verified against the operator-provided digest, promoted, and
verified again before execution. Mutation requires protected artifact paths and
these inputs:

```sh
-e proxmox_vgpu_host_apply=true \
-e proxmox_vgpu_host_reboot=true \
-e proxmox_vgpu_host_confirmation=apply-proxmox-vgpu-host
```

If Nouveau is loaded, the role applies the blacklist, rebuilds the initramfs,
and performs the approved reboot before invoking the Manager installer. It then
selects matching `proxmox-headers-*` packages on current Proxmox releases, with
a `pve-headers-*` fallback for older releases. A successful Manager installation
triggers its final reboot. The role intentionally does not create mediated
devices. Run `proxmox_vgpu_mdev` after the final reboot and after the Manager
exposes the selected type. There is no automatic host rollback; preserve a
protected pre-change checkpoint.
