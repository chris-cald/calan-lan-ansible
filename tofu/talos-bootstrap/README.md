# Talos bootstrap

This guarded OpenTofu root creates one vanilla Talos control-plane VM from a
caller-pinned stock installer ISO, applies the Talos control-plane
configuration, bootstraps the cluster, and returns sensitive client configs.
It intentionally has no GPU, mediated-device, or NVIDIA settings.

All inputs, state, saved plans, and outputs must stay in caller-owned protected
paths outside this repository. `talos_bootstrap_apply` defaults to false; every
plan or apply stops unless both it and
`talos_bootstrap_confirmation=apply-talos-bootstrap` are supplied. VM and ISO
destruction are blocked by `prevent_destroy`; use an approved recovery process
rather than treating this root as a rollback tool.

The caller provides the Proxmox node, datastores, VM ID/name, bridge, reachable
Talos address, cluster endpoint, installer URL/SHA-256, and install disk. The
Proxmox token needs only the VM lifecycle permissions for that caller-selected
VM plus `Datastore.AllocateTemplate`, `Sys.Audit`, and `Sys.Modify` to fetch
the ISO. A DHCP reservation is acceptable when it produces the supplied stable
address; otherwise supply a protected Talos network patch through
`machine_config_patches`.

```sh
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu init -backend=false -lockfile=readonly -input=false
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu validate
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu plan -state=/protected/talos-bootstrap.tfstate \
  -var-file=/protected/talos-bootstrap.tfvars \
  -var='talos_bootstrap_apply=true' \
  -var='talos_bootstrap_confirmation=apply-talos-bootstrap' \
  -out=/protected/talos-bootstrap.tfplan
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu apply -state=/protected/talos-bootstrap.tfstate \
  /protected/talos-bootstrap.tfplan
```

Inspect the saved plan before applying. Write sensitive outputs directly to
protected files with `tofu output -raw`; never commit them.
