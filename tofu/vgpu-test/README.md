# Disposable vGPU VM test root

This root is disabled by default. It creates one cloned test VM and attaches a
caller-created mediated device only when all protected inputs are supplied and
`vgpu_test_confirmation=apply-disposable-vgpu-test`.

Keep endpoint, token, node, template, VM ID, PCI identifier, mdev UUID, state,
and plans outside Git. The vGPU E2E wrapper resolves the node from NetBox or
its protected fallback and overrides `vgpu_test_node_name`; direct use must set
that variable explicitly. Run from the protected controller:

```sh
tofu init -backend=false
tofu validate
tofu plan -var-file=/absolute/path/vgpu-test.tfvars
```

Apply only after the guarded Ansible host workflow exposes the selected mdev
profile and a disposable VM snapshot/cleanup owner is recorded.

The root enables the Proxmox QEMU agent and exports a non-secret `vgpu_test`
handoff containing the VM, attached mdev, and DHCP IPv4 addresses. The custom
Talos installer must include `siderolabs/qemu-guest-agent`; otherwise the DHCP
handoff is unavailable. After apply, pass the protected state and immutable
Talos build record to `talos/vgpu-extension/provision.py` to generate the
Talos config, kubeconfig, and protected end-to-end run record.
