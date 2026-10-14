# Talos vGPU trusted module key

Use this flow when an external kernel module must load with Talos kernel module
signature enforcement enabled.

## Protected state

Keep keys and build metadata outside Git, for example:

```text
~/.local/state/calan-vgpu/pki/talos-module-signing.key
~/.local/state/calan-vgpu/pki/talos-module-signing.x509
~/.local/state/calan-vgpu/talos-kernel-trusted-key.json
```

## Roles

- `self_signed_pki` creates protected self-signed cert/key material.
- `talos_kernel_trusted_key` stages the certificate into a selected Talos kernel
  source tree and writes the trusted-key config fragment.

The same private key must sign the GRID modules built for that exact kernel.

## Guarded apply

```bash
ansible-playbook playbooks/talos-vgpu-trusted-key.yml \
  -e talos_vgpu_protected_state=$HOME/.local/state/calan-vgpu \
  -e self_signed_pki_apply=true \
  -e self_signed_pki_confirmation=apply-self-signed-pki \
  -e talos_kernel_trusted_key_apply=true \
  -e talos_kernel_trusted_key_confirmation=apply-talos-kernel-trusted-key \
  -e talos_kernel_trusted_key_kernel_source_directory=/absolute/path/to/linux
```

Build commands remain opt-in with `talos_kernel_trusted_key_build=true`.
