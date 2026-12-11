#!/usr/bin/env bash
# Create caller-owned, private inputs for docs/vanilla-plex-runbook.md.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  printf 'usage: %s BUNDLE_DIRECTORY\n' "$0" >&2
  exit 2
fi

bundle=$1
if [[ "$bundle" != /* ]]; then
  printf 'bundle path must be absolute: %s\n' "$bundle" >&2
  exit 2
fi
if [[ -e "$bundle" || -L "$bundle" ]]; then
  printf 'refusing existing or symlinked bundle path: %s\n' "$bundle" >&2
  exit 1
fi

umask 077
mkdir -m 700 "$bundle"
mkdir -m 700 "$bundle/state" "$bundle/plans"

cat >"$bundle/README.md" <<'EOF'
# Vanilla Plex protected input bundle

Fill every `__REQUIRED__` value from your approved controller records; do not
copy this bundle into Git. This initializer deliberately does not collect or
store an Ansible become password. Add `--ask-become-pass` to each Ansible
command if the selected host requires it.

Use `deployment.env` to set the runbook variables. The Talos kubeconfig path
is produced after the bootstrap apply; then update `flux-inputs.yml` and
`talos-flux.tfvars` with that protected path. Review every saved plan before
its matching apply. The Flux branch is `staging`, which has been published.
EOF

cat >"$bundle/inventory.ini" <<'EOF'
[proxmox_existing]
# __REQUIRED__: approved Proxmox host and connection variables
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

cat >"$bundle/flux-inputs.yml" <<'EOF'
flux_bootstrap_git_url: "__REQUIRED__"
flux_bootstrap_git_branch: "staging"
flux_bootstrap_git_path: "kubernetes/clusters/talos"
flux_bootstrap_private_key_file: "__REQUIRED__"
flux_bootstrap_kubeconfig: "__REQUIRED__: generated after Talos bootstrap"
EOF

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

chmod 600 "$bundle"/{README.md,inventory.ini,platform-inputs.yml,talos-bootstrap.tfvars,flux-inputs.yml,talos-flux.tfvars,deployment.env}
printf 'Created private vanilla Plex input bundle at %s\n' "$bundle"
printf 'Fill __REQUIRED__ values, then source %s/deployment.env before following the runbook.\n' "$bundle"
