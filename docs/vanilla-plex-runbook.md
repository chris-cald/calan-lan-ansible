# Vanilla Plex platform runbook

This is the Phase 1 path from a prepared Proxmox host to a reachable vanilla
Plex service. It uses Ansible for guarded host preparation, OpenTofu for the
Talos VM and NetBox-derived MetalLB substitution, Talos for the node, and Flux
for Kubernetes resources. It does not install vGPU software or prove hardware
transcoding.

Keep every inventory, tfvars file, state file, saved plan, kubeconfig, Talos
config, and Git credential under a protected caller-owned path. Run every
saved-plan review before its matching apply. No command below implies rollback:
VM and ISO destruction remain blocked, and workload-storage cleanup needs its
own approval.

To create private input templates, a Flux deploy key, and a runnable path map
without storing an Ansible become password, run
`scripts/init_vanilla_plex_bundle.sh /protected/calan-plex`. Add the generated
`flux-deploy-key.pub` as a write-capable repository deploy key, fill its
`__REQUIRED__` values, and source `deployment.env`; add `--ask-become-pass` to
Ansible commands only when the approved host requires it. The helper derives
`flux_bootstrap_git_url` from `git remote get-url origin`, converting GitHub
HTTPS origins to the required SSH URL; confirm it in `flux-inputs.yml`.

Input hints: `inventory.ini` stays separate because NetBox/controller inventory
is structured; its `[proxmox_existing]` group may list one or more approved
standard PVE nodes. Take the platform checkpoint values from approved Ansible
controller records; take PVE endpoint, token, node, datastore, bridge, and
unused VM ID from approved Proxmox records; take the Talos installer URL
and SHA-256 from the approved release record. The helper writes the Flux key
pair and state/plan paths; after Talos bootstraps, replace the kubeconfig
placeholders with the generated protected path. Take NetBox URL, API token, and
MetalLB tag from the approved NetBox controller record.

## 1. Offline checks

```sh
python3 tests/test_talos_foundation.py
python3 tests/test_plex_vanilla.py
kubectl kustomize kubernetes/clusters/talos
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu -chdir=tofu/talos-bootstrap init -backend=false -lockfile=readonly -input=false
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu -chdir=tofu/talos-bootstrap validate
```

## 2. Discover and prepare Proxmox

```sh
ansible-playbook -i "$INVENTORY" playbooks/platform-orchestration.yml \
  -e "platform_orchestration_inventory=$INVENTORY"

ansible-playbook -i "$INVENTORY" playbooks/platform-orchestration.yml \
  -e "platform_orchestration_inventory=$INVENTORY" \
  -e @"$PLATFORM_INPUTS" \
  -e platform_orchestration_mode=apply \
  -e platform_orchestration_confirmation=apply-selected-platform-roles \
  -e "talos_handoff_opentofu_root=$PWD/tofu/talos-bootstrap" \
  -e "talos_handoff_tfvars_path=$TALOS_BOOTSTRAP_TFVARS"
```

`$PLATFORM_INPUTS` selects only the caller-approved non-vGPU platform roles and
must provide the protected checkpoint inputs. Stop if discovery and apply select
different targets.

## 3. Build Talos

```sh
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu -chdir=tofu/talos-bootstrap plan \
  -state="$TALOS_BOOTSTRAP_STATE" \
  -var-file="$TALOS_BOOTSTRAP_TFVARS" \
  -var='talos_bootstrap_apply=true' \
  -var='talos_bootstrap_confirmation=apply-talos-bootstrap' \
  -out="$TALOS_BOOTSTRAP_PLAN"
tofu -chdir=tofu/talos-bootstrap show "$TALOS_BOOTSTRAP_PLAN"
TF_DATA_DIR=/protected/talos-bootstrap-data \
  tofu -chdir=tofu/talos-bootstrap apply \
  -state="$TALOS_BOOTSTRAP_STATE" "$TALOS_BOOTSTRAP_PLAN"

umask 077
tofu -chdir=tofu/talos-bootstrap output -state="$TALOS_BOOTSTRAP_STATE" \
  -raw talosconfig >"$TALOSCONFIG"
tofu -chdir=tofu/talos-bootstrap output -state="$TALOS_BOOTSTRAP_STATE" \
  -raw kubeconfig >"$KUBECONFIG"
talosctl --talosconfig "$TALOSCONFIG" health --wait-timeout=10m
```

The caller supplies a checksum-pinned stock installer URL and a stable Talos
address in the protected tfvars file. Stop on an unexpected replacement, disk,
bridge, or network change.

## 4. Bootstrap Flux and publish the MetalLB pool

```sh
ansible-playbook -i 'localhost,' playbooks/flux-tooling.yml \
  -e @"$FLUX_INPUTS" \
  -e flux_tooling_apply=true \
  -e flux_tooling_confirmation=install-flux-tooling \
  -e flux_bootstrap_apply=true \
  -e flux_bootstrap_confirmation=bootstrap-flux

TF_DATA_DIR=/protected/talos-flux-data \
  tofu -chdir=tofu/talos init -backend=false -lockfile=readonly -input=false
TF_DATA_DIR=/protected/talos-flux-data \
  tofu -chdir=tofu/talos plan \
  -state="$TALOS_FLUX_STATE" -var-file="$TALOS_FLUX_TFVARS" \
  -var='apply=true' \
  -var='confirmation=apply-talos-flux-substitutions' \
  -out="$TALOS_FLUX_PLAN"
tofu -chdir=tofu/talos show "$TALOS_FLUX_PLAN"
TF_DATA_DIR=/protected/talos-flux-data \
  tofu -chdir=tofu/talos apply -state="$TALOS_FLUX_STATE" "$TALOS_FLUX_PLAN"
```

## 5. Reconcile and verify Plex

```sh
export KUBECONFIG
flux reconcile source git flux-system -n flux-system
flux reconcile kustomization metallb-release -n flux-system --with-source
flux reconcile kustomization metallb-config -n flux-system --with-source
flux reconcile kustomization plex -n flux-system --with-source
flux wait kustomization metallb-config -n flux-system --for=condition=ready --timeout=5m
flux wait kustomization plex -n flux-system --for=condition=ready --timeout=5m
kubectl -n plex rollout status deployment/plex --timeout=5m
plex_ip=$(kubectl -n plex get service/plex -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
test -n "$plex_ip"
curl --fail --location --connect-timeout 5 --max-time 30 "http://$plex_ip:32400/web/"
```

Success is Flux Ready, a MetalLB address from the NetBox-reserved pool, and a
reachable Plex `/web/` response. The baseline Plex config is ephemeral; add a
caller-approved persistent binding before retaining libraries. vGPU, device
plugins, and hardware-transcoding proof are Phase 2 work after this succeeds.
