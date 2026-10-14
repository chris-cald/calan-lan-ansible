# self_signed_pki

Creates caller-owned self-signed certificates in a protected directory outside
this checkout. private keys never enter the checkout.

Default output:

- `~/.local/state/calan-vgpu/pki/talos-module-signing.key`
- `~/.local/state/calan-vgpu/pki/talos-module-signing.x509`

The role is default-disabled. Live creation requires:

```yaml
self_signed_pki_apply: true
self_signed_pki_confirmation: apply-self-signed-pki
```

Use the generated Talos module-signing certificate with
`talos_kernel_trusted_key`, and use the matching private key to sign external
GRID modules built for that kernel.
