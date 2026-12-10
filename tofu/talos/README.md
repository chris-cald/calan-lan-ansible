# Talos Flux substitutions

This OpenTofu root has one responsibility: read the reserved MetalLB
prefix from NetBox and make it available to Flux as a ConfigMap.

Provide `proxmox_endpoint`, `proxmox_api_token`, `netbox_url`,
`netbox_api_token`, `metallb_netbox_tag`, and `kubeconfig_path` from protected
Semaphore/OpenTofu inputs. The NetBox token must be read-only; the Proxmox
token must use the least privileges required by the VM module. TLS verification
is required unless the caller explicitly sets `proxmox_insecure`. Do not commit
a `.tfvars` file, kubeconfig, address, or credential.

After the Talos cluster and Flux namespace exist, use only protected caller
inputs:

```bash
tofu init -lockfile=readonly
tofu validate
tofu plan -var-file=/protected/talos-flux.tfvars \
  -var='apply=true' \
  -var='confirmation=apply-talos-flux-substitutions'
tofu apply -var-file=/protected/talos-flux.tfvars \
  -var='apply=true' \
  -var='confirmation=apply-talos-flux-substitutions'
```

`apply` defaults to false. Both it and the typed confirmation are required at
plan and apply time for the sole managed object, the in-cluster substitution
ConfigMap. Applying changes to NetBox is intentionally impossible from this
root.
