# talos_kernel_trusted_key

Stages a protected module-signing certificate into a Talos/Linux kernel source
tree and writes a minimal config fragment for a kernel that trusts externally
signed modules.

This role does **not** generate private keys. Use `self_signed_pki` for that.
The module signing key must be reused to sign external GRID modules built for
this exact kernel.

Default-disabled guard:

```yaml
talos_kernel_trusted_key_apply: true
talos_kernel_trusted_key_confirmation: apply-talos-kernel-trusted-key
talos_kernel_trusted_key_kernel_source_directory: /absolute/path/to/linux
```

Outputs:

- staged cert: `certs/calan-module-signing.x509` under the kernel source
- config fragment: `calan-module-signing.config`
- protected metadata JSON under `~/.local/state/calan-vgpu/`

The optional build command is disabled by default. Enable it only when the
caller has selected the exact Talos kernel source and build command:

```yaml
talos_kernel_trusted_key_build: true
talos_kernel_trusted_key_build_command:
  - make
  - olddefconfig
```
