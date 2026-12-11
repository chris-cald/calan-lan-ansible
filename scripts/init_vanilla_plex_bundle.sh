#!/usr/bin/env bash
# Create caller-owned, private inputs for docs/vanilla-plex-runbook.md.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  printf 'usage: %s BUNDLE_DIRECTORY\n' "$0" >&2
  exit 2
fi

bundle=$1
bundle_parent=$(dirname -- "$bundle")
bundle_name=$(basename -- "$bundle")
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo_root=$(cd -- "$script_dir/.." && pwd)
origin_url=$(git -C "$repo_root" remote get-url origin 2>/dev/null || true)
if [[ "$origin_url" == https://github.com/* ]]; then
  flux_git_url="ssh://git@github.com/${origin_url#https://github.com/}"
elif [[ "$origin_url" == git@github.com:* ]]; then
  flux_git_url="ssh://git@github.com/${origin_url#git@github.com:}"
elif [[ "$origin_url" == ssh://git@github.com/* ]]; then
  flux_git_url="$origin_url"
else
  flux_git_url="__REQUIRED__"
fi

if [[ "$bundle" != /* ]]; then
  printf 'bundle path must be absolute: %s\n' "$bundle" >&2
  exit 2
fi
if [[ -e "$bundle" || -L "$bundle" ]]; then
  printf 'refusing existing or symlinked bundle path: %s\n' "$bundle" >&2
  exit 1
fi
if ! cd -P -- "$bundle_parent"; then
  printf 'bundle parent does not exist: %s\n' "$bundle_parent" >&2
  exit 1
fi
bundle_parent=$(pwd -P)
parent_stat=$(stat -f '%u %Lp' . 2>/dev/null || stat -c '%u %a' .) || {
  printf 'cannot inspect bundle parent: %s\n' "$bundle_parent" >&2
  exit 1
}
read -r parent_owner parent_mode <<<"$parent_stat"
if [[ "$parent_owner" != $(id -u) ]] || (( (8#$parent_mode & 8#022) != 0 )); then
  printf 'bundle parent must be caller-owned and not group/world-writable: %s\n' "$bundle_parent" >&2
  exit 1
fi

created_bundle=false
completed=false
cleanup_bundle() {
  if [[ "$created_bundle" == true && "$completed" == false ]]; then
    rm -rf -- "$bundle_name"
  fi
}
trap cleanup_bundle EXIT
umask 077
mkdir -m 700 "$bundle_name"
created_bundle=true
cd -- "$bundle_name"
bundle=$(pwd -P)
mkdir -m 700 state plans
if ! command -v ssh-keygen >/dev/null 2>&1; then
  printf 'ssh-keygen is required to create the Flux deploy key.\n' >&2
  exit 1
fi
ssh-keygen -q -t ed25519 -N '' -C calan-plex-flux -f "$bundle/flux-deploy-key" </dev/null
chmod 600 "$bundle/flux-deploy-key"
chmod 644 "$bundle/flux-deploy-key.pub"

cat >"$bundle/README.md" <<'EOF'
# Vanilla Plex protected input bundle

Fill every `__REQUIRED__` value from your approved controller records; do not
copy this bundle into Git. This initializer deliberately does not collect or
store an Ansible become password. Add `--ask-become-pass` to each Ansible
command if the selected host requires it.

Use `deployment.env` to set the runbook variables. The Talos kubeconfig path
is produced after the bootstrap apply; then update `flux-inputs.yml` and
`talos-flux.tfvars` with that protected path. Add `flux-deploy-key.pub` as a
repository deploy key with write access before Flux bootstrap; its matching
private key is already referenced by `flux-inputs.yml`. Review every saved plan
before its matching apply. The Flux branch is `staging`, which has been
published.
EOF

cat >"$bundle/inventory.ini" <<'EOF'
[proxmox_existing]
# __REQUIRED__: one or more approved standard PVE nodes and connection variables
EOF

cat >"$bundle/platform-inputs.yml" <<'EOF'
platform_orchestration_requested_roles:
  - proxmox_existing
# __REQUIRED__: caller-approved platform checkpoint inputs, if the selected role needs them.
EOF

cat >"$bundle/talos-bootstrap.tfvars" <<'EOF'
proxmox_endpoint       = "__REQUIRED__"
proxmox_api_token      = "__REQUIRED__"
proxmox_node_name      = "__REQUIRED__"
iso_datastore_id       = "__REQUIRED__"
vm_datastore_id        = "__REQUIRED__"
vm_name                = "__REQUIRED__"
vm_id                  = 0 # __REQUIRED__: unused VM ID
network_bridge         = "__REQUIRED__"
control_plane_address  = "__REQUIRED__"
cluster_name           = "__REQUIRED__"
cluster_endpoint       = "__REQUIRED__"
installer_url          = "__REQUIRED__"
installer_sha256       = "__REQUIRED__"
install_disk           = "__REQUIRED__"
EOF

yaml_scalar() {
  python3 -c 'import json, sys; print(json.dumps(sys.argv[1]))' "$1"
}
{
  printf 'flux_bootstrap_git_url: %s\n' "$(yaml_scalar "$flux_git_url")"
  printf 'flux_bootstrap_git_branch: "staging"\n'
  printf 'flux_bootstrap_git_path: "kubernetes/clusters/talos"\n'
  printf 'flux_bootstrap_private_key_file: %s\n' "$(yaml_scalar "$bundle/flux-deploy-key")"
  printf 'flux_bootstrap_kubeconfig: "__REQUIRED__: generated after Talos bootstrap"\n'
} >"$bundle/flux-inputs.yml"

cat >"$bundle/talos-flux.tfvars" <<'EOF'
netbox_url          = "__REQUIRED__"
netbox_api_token    = "__REQUIRED__"
metallb_netbox_tag  = "__REQUIRED__"
kubeconfig_path     = "__REQUIRED__: generated after Talos bootstrap"
EOF

write_export() {
  printf 'export %s=%q\n' "$1" "$2"
}
{
  write_export INVENTORY "$bundle/inventory.ini"
  write_export PLATFORM_INPUTS "$bundle/platform-inputs.yml"
  write_export TALOS_BOOTSTRAP_TFVARS "$bundle/talos-bootstrap.tfvars"
  write_export TALOS_BOOTSTRAP_STATE "$bundle/state/talos-bootstrap.tfstate"
  write_export TALOS_BOOTSTRAP_PLAN "$bundle/plans/talos-bootstrap.tfplan"
  write_export TALOSCONFIG "$bundle/state/talosconfig"
  write_export KUBECONFIG "$bundle/state/kubeconfig"
  write_export FLUX_INPUTS "$bundle/flux-inputs.yml"
  write_export TALOS_FLUX_TFVARS "$bundle/talos-flux.tfvars"
  write_export TALOS_FLUX_STATE "$bundle/state/talos-flux.tfstate"
  write_export TALOS_FLUX_PLAN "$bundle/plans/talos-flux.tfplan"
} >"$bundle/deployment.env"

chmod 600 "$bundle"/{README.md,inventory.ini,platform-inputs.yml,talos-bootstrap.tfvars,flux-inputs.yml,talos-flux.tfvars,deployment.env,flux-deploy-key}
chmod 644 "$bundle/flux-deploy-key.pub"
completed=true
printf 'Created private vanilla Plex input bundle at %s\n' "$bundle"
printf 'Fill __REQUIRED__ values, then source %s/deployment.env before following the runbook.\n' "$bundle"
