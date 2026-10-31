#!/usr/bin/env bash
# Interactive, guarded controller for the disposable Proxmox/Talos vGPU proof.
set -Eeuo pipefail
umask 077

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ENV_FILE=${VGPU_E2E_ENV:-}
NONINTERACTIVE=${VGPU_E2E_NONINTERACTIVE:-0}
AUTO_APPROVE=${VGPU_E2E_AUTO_APPROVE:-0}
ASK_BECOME_PASS=${VGPU_E2E_ASK_BECOME_PASS:-0}
BECOME_PASSWORD_FILE=${VGPU_E2E_BECOME_PASSWORD_FILE:-}
APPLY_UNLOCK=${VGPU_E2E_APPLY_UNLOCK:-0}
APPLY_UNLOCK_CLI=0
VGPU_E2E_FORCE_TALOS_PROVISION=${VGPU_E2E_FORCE_TALOS_PROVISION:-0}
COLLECT_INPUTS=0
CURRENT_STAGE="startup"
GUEST_CHECKPOINT_REACHED=0
KUBERNETES_CHECKPOINT_REACHED=0

usage() {
  cat <<'EOF'
Usage: vgpu-e2e-runbook.sh [--env /protected/vgpu-e2e.env] [--collect-inputs] [--ask-become-pass] [--become-password-file /protected/helper] [--apply-unlock] [--non-interactive] [--yes]

Source a protected environment file, then run the guarded disposable vGPU
workflow. --collect-inputs creates only missing protected input files.
--ask-become-pass passes Ansible's private sudo-password prompt to each guarded
host phase. --become-password-file uses Ansible's native protected password
provider and verifies it read-only before mutation. --apply-unlock requests the self-supported post-install DualCoder
unlock; declining it continues the bootstrap. --non-interactive requires every
manual input and --yes requires the explicit VGPU_E2E_AUTO_APPROVE=1
acknowledgement for mutation stages.
EOF
}

while (($#)); do
  case "$1" in
    --env) ENV_FILE=${2:?--env requires a file}; shift 2 ;;
    --collect-inputs) COLLECT_INPUTS=1; shift ;;
    --ask-become-pass) ASK_BECOME_PASS=1; shift ;;
    --become-password-file) BECOME_PASSWORD_FILE=${2:?--become-password-file requires a file}; shift 2 ;;
    --apply-unlock) APPLY_UNLOCK=1; APPLY_UNLOCK_CLI=1; shift ;;
    --non-interactive) NONINTERACTIVE=1; shift ;;
    --yes) AUTO_APPROVE=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) printf 'Unknown argument: %s\n' "$1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -n "$ENV_FILE" ]]; then
  [[ -r "$ENV_FILE" ]] || { printf 'Protected environment file is unreadable: %s\n' "$ENV_FILE" >&2; exit 2; }
  # The caller explicitly selected this protected file.
  # shellcheck disable=SC1090
  source "$ENV_FILE"
fi

if ((APPLY_UNLOCK_CLI == 0)); then
  APPLY_UNLOCK=${VGPU_E2E_APPLY_UNLOCK:-$APPLY_UNLOCK}
fi
BECOME_PASSWORD_FILE=${VGPU_E2E_BECOME_PASSWORD_FILE:-$BECOME_PASSWORD_FILE}

REPO=$SCRIPT_DIR
VGPU_PRIVATE_DIR=${VGPU_PRIVATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/calan-vgpu}
TF_DATA_DIR=${TF_DATA_DIR:-$VGPU_PRIVATE_DIR/tofu/vgpu-test-data}
VGPU_TOFU_STATE=${VGPU_TOFU_STATE:-$VGPU_PRIVATE_DIR/tofu/vgpu-test.tfstate}
VGPU_TOFU_PLAN=${VGPU_TOFU_PLAN:-$VGPU_PRIVATE_DIR/tofu/vgpu-test.plan}
VGPU_RUN_DIRECTORY=${VGPU_RUN_DIRECTORY:-$VGPU_PRIVATE_DIR/runs/vgpu-test}
VGPU_RCA_DIRECTORY=${VGPU_RCA_DIRECTORY:-$VGPU_PRIVATE_DIR/rca/vgpu-rebuild-$(date -u +%Y%m%d_%H%M%S)}
VGPU_COMPAT_MANIFEST=${VGPU_COMPAT_MANIFEST:-$VGPU_PRIVATE_DIR/vgpu-compatibility.yml}
VGPU_BUILD_RECORD=${VGPU_BUILD_RECORD:-$VGPU_PRIVATE_DIR/talos-vgpu-extension.json}
VGPU_REGISTRY_AUTH_FILE=${VGPU_REGISTRY_AUTH_FILE:-}
PROXMOX_VGPU_INVENTORY=${PROXMOX_VGPU_INVENTORY:-$VGPU_PRIVATE_DIR/inventory/proxmox-vgpu.ini}
PROXMOX_VGPU_HOST_VARS=${PROXMOX_VGPU_HOST_VARS:-$VGPU_PRIVATE_DIR/ansible/vgpu-host.yml}
PROXMOX_VGPU_UNLOCK_VARS=${PROXMOX_VGPU_UNLOCK_VARS:-$VGPU_PRIVATE_DIR/ansible/vgpu-unlock.yml}
PROXMOX_VGPU_MDEV_VARS=${PROXMOX_VGPU_MDEV_VARS:-$VGPU_PRIVATE_DIR/ansible/vgpu-mdev.yml}
VGPU_TFVARS=${VGPU_TFVARS:-$VGPU_PRIVATE_DIR/tofu/vgpu-test.tfvars}
TALOS_INSTALLER_ISO=${TALOS_INSTALLER_ISO:-$VGPU_PRIVATE_DIR/talos/installer.iso}
TALOS_ISO_FILE=${TALOS_ISO_FILE:-}
TALOS_ISO_VERSION=${TALOS_ISO_VERSION:-}
TALOS_TEMPLATE_ID_FILE=${TALOS_TEMPLATE_ID_FILE:-$VGPU_PRIVATE_DIR/talos/template-vm-id}
VGPU_TEST_VM_ID_FILE=${VGPU_TEST_VM_ID_FILE:-$VGPU_PRIVATE_DIR/talos/test-vm-id}
TALOS_TEMPLATE_STORAGE=${TALOS_TEMPLATE_STORAGE:-local-lvm}
METALLB_POOL_CIDR=${METALLB_POOL_CIDR:-}
PLEX_CLAIM_FILE=${PLEX_CLAIM_FILE:-}
PROXMOX_SSH_TARGET=${PROXMOX_SSH_TARGET:-}
PROXMOX_VGPU_NODE=${PROXMOX_VGPU_NODE:-}
PROXMOX_ENDPOINT_TFVARS=${PROXMOX_ENDPOINT_TFVARS:-$VGPU_PRIVATE_DIR/tofu/proxmox-endpoint-from-netbox.tfvars}
NETBOX_URL=${NETBOX_URL:-}
NETBOX_TOKEN=${NETBOX_TOKEN:-}
NETBOX_VGPU_INVENTORY=${NETBOX_VGPU_INVENTORY:-$VGPU_PRIVATE_DIR/inventory/netbox-proxmox-vgpu.yml}
[[ "$NETBOX_VGPU_INVENTORY" == *.ini ]] && NETBOX_VGPU_INVENTORY="$VGPU_PRIVATE_DIR/inventory/netbox-proxmox-vgpu.yml"
FLUX_GIT_URL=${FLUX_GIT_URL:-}
FLUX_GIT_BRANCH=${FLUX_GIT_BRANCH:-main}
FLUX_GIT_PRIVATE_KEY_FILE=${FLUX_GIT_PRIVATE_KEY_FILE:-}
FLUX_NAMESPACE=${FLUX_NAMESPACE:-flux-system}
FLUX_SOURCE_NAME=${FLUX_SOURCE_NAME:-flux-system}
VGPU_FLUX_KUSTOMIZATION=${VGPU_FLUX_KUSTOMIZATION:-vgpu-test}
VGPU_NAMESPACE=${VGPU_NAMESPACE:-vgpu-test}
VGPU_NODE_LABEL=${VGPU_NODE_LABEL:-vgpu.example.invalid/test=true}
VGPU_JOIN_MACHINE_CONFIG=${VGPU_JOIN_MACHINE_CONFIG:-}
VGPU_SECRETS=${VGPU_SECRETS:-}
TALOSCONFIG=${TALOSCONFIG:-}

export REPO VGPU_PRIVATE_DIR TF_DATA_DIR VGPU_TOFU_STATE VGPU_TOFU_PLAN VGPU_RUN_DIRECTORY VGPU_RCA_DIRECTORY
export VGPU_COMPAT_MANIFEST VGPU_BUILD_RECORD VGPU_REGISTRY_AUTH_FILE PROXMOX_VGPU_INVENTORY PROXMOX_VGPU_HOST_VARS
export TALOS_INSTALLER_ISO TALOS_ISO_FILE TALOS_ISO_VERSION TALOS_TEMPLATE_ID_FILE VGPU_TEST_VM_ID_FILE TALOS_TEMPLATE_STORAGE METALLB_POOL_CIDR PLEX_CLAIM_FILE
export PROXMOX_VGPU_UNLOCK_VARS PROXMOX_VGPU_MDEV_VARS VGPU_TFVARS PROXMOX_SSH_TARGET PROXMOX_VGPU_NODE PROXMOX_ENDPOINT_TFVARS
export NETBOX_URL NETBOX_VGPU_INVENTORY
export FLUX_GIT_URL FLUX_GIT_BRANCH FLUX_GIT_PRIVATE_KEY_FILE FLUX_NAMESPACE FLUX_SOURCE_NAME
export VGPU_FLUX_KUSTOMIZATION VGPU_NAMESPACE VGPU_NODE_LABEL VGPU_JOIN_MACHINE_CONFIG VGPU_SECRETS

case "$ASK_BECOME_PASS" in
  0|1) ;;
  *) printf 'VGPU_E2E_ASK_BECOME_PASS must be 0 or 1.\n' >&2; exit 2 ;;
esac
case "$APPLY_UNLOCK" in
  0|1) ;;
  *) printf 'VGPU_E2E_APPLY_UNLOCK must be 0 or 1.\n' >&2; exit 2 ;;
esac
if [[ -n "$BECOME_PASSWORD_FILE" ]]; then
  [[ "$ASK_BECOME_PASS" == 0 ]] || { printf 'Use either --ask-become-pass or --become-password-file, not both.\n' >&2; exit 2; }
  [[ -x "$BECOME_PASSWORD_FILE" ]] || { printf 'BECOME_PASSWORD_FILE must be an executable protected password provider.\n' >&2; exit 2; }
  ANSIBLE_BECOME_ARGS=(--become-password-file "$BECOME_PASSWORD_FILE")
else
  ANSIBLE_BECOME_ARGS=()
  [[ "$ASK_BECOME_PASS" == 1 ]] && ANSIBLE_BECOME_ARGS=(--ask-become-pass)
fi

is_interactive() {
  [[ "$NONINTERACTIVE" != 1 && ( -t 0 || ${VGPU_E2E_INTERACTIVE:-0} == 1 ) ]]
}

fail() {
  printf '\nERROR: %s\n' "$*" >&2
  exit 1
}

require_value() {
  local name=$1 prompt=$2 value=${!1:-}
  if [[ -z "$value" ]] && is_interactive; then
    read -r -p "$prompt: " value
    printf -v "$name" '%s' "$value"
  fi
  [[ -n "${!name:-}" ]] || fail "$name is required; set it in the protected environment."
}

require_file() {
  local name=$1 prompt=$2
  require_value "$name" "$prompt"
  while [[ ! -r "${!name}" ]]; do
    if ! is_interactive; then
      fail "$name is unreadable: ${!name}"
    fi
    printf '%s is unreadable: %s\n' "$name" "${!name}" >&2
    read -r -p "$prompt: " value
    printf -v "$name" '%s' "$value"
  done
}

absolute_file_path() {
  local path=$1 directory
  directory=$(cd -P -- "$(dirname -- "$path")" && pwd)
  printf '%s/%s\n' "$directory" "$(basename -- "$path")"
}

netbox_failure_reason() {
  local message=$1
  if [[ "$message" =~ HTTP\ Error\ ([0-9]{3}) ]]; then
    printf 'HTTP %s' "${BASH_REMATCH[1]}"
  elif [[ "$message" == *'expected one active NetBox device'* ]]; then
    printf 'no unique active device'
  elif [[ "$message" == *'timed out'* ]]; then
    printf 'timeout'
  else
    printf 'unavailable'
  fi
}

prepare_proxmox_endpoint() {
  local directory temporary
  [[ "$PROXMOX_SSH_TARGET" =~ ^[A-Za-z0-9][A-Za-z0-9.:-]*$ ]] || fail "NetBox did not provide a safe Proxmox API host."
  directory=$(dirname "$PROXMOX_ENDPOINT_TFVARS")
  mkdir -p "$directory"
  temporary=$(mktemp "$directory/.proxmox-endpoint.XXXXXX")
  chmod 600 "$temporary"
  printf 'proxmox_endpoint = "https://%s:8006/api2/json"\n' "$PROXMOX_SSH_TARGET" > "$temporary"
  mv -f "$temporary" "$PROXMOX_ENDPOINT_TFVARS"
}

write_scoped_proxmox_inventory() {
  local candidate=$1 inventory_json=$2 directory temporary selected listed
  [[ "$candidate" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]] || fail "Selected Proxmox inventory host is unsafe."
  directory="$VGPU_PRIVATE_DIR/inventory"
  selected="$directory/proxmox-vgpu-selected.ini"
  mkdir -p "$directory"
  temporary=$(mktemp "$directory/.proxmox-vgpu-selected.XXXXXX")
  chmod 600 "$temporary"
  {
    printf '[proxmox_vgpu]\n%s' "$candidate"
    jq -r --arg host "$candidate" '
      ._meta.hostvars[$host] | to_entries[] |
      select(.key == "ansible_host" or .key == "ansible_user" or .key == "ansible_port" or .key == "ansible_ssh_private_key_file" or .key == "ansible_ssh_common_args") |
      select(.value | type == "string" or type == "number") |
      " \(.key)=\(.value | @sh)"
    ' <<<"$inventory_json"
    printf '\n'
  } > "$temporary"
  listed=$(ansible-inventory -i "$temporary" --list) || {
    rm -f "$temporary"
    fail "Could not validate the selected Proxmox inventory host."
  }
  [[ $(jq -r --arg host "$candidate" '.proxmox_vgpu.hosts | length == 1 and .[0] == $host' <<<"$listed") == true ]] || {
    rm -f "$temporary"
    fail "expected exactly one selected inventory host"
  }
  mv -f "$temporary" "$selected"
  SCOPED_PROXMOX_VGPU_INVENTORY=$selected
}

select_proxmox_target() {
  local candidate inventory_json result
  inventory_json=$1
  while IFS= read -r candidate; do
    result=$(env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible -i "$PROXMOX_VGPU_INVENTORY" "$candidate" -m ansible.builtin.command -a 'lspci -Dnn' -o 2>/dev/null) || continue
    [[ "$result" == *'10de:'* ]] || continue
    PROXMOX_SSH_TARGET=$(jq -r --arg host "$candidate" '._meta.hostvars[$host].ansible_host | select(type == "string" and length > 0) // $host' <<<"$inventory_json")
    PROXMOX_SSH_TARGET=${PROXMOX_SSH_TARGET%%/*}
    [[ "$PROXMOX_SSH_TARGET" =~ ^[A-Za-z0-9][A-Za-z0-9.:-]*$ ]] || fail "NetBox returned unsafe Proxmox connection data."
    PROXMOX_VGPU_NODE=$(safe_sudo_value host-shortname)
    [[ "$PROXMOX_VGPU_NODE" =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]] || fail "Could not discover the selected Proxmox node name."
    write_scoped_proxmox_inventory "$candidate" "$inventory_json"
    PROXMOX_VGPU_INVENTORY=$SCOPED_PROXMOX_VGPU_INVENTORY
    printf 'Selected online NVIDIA-capable Proxmox node from NetBox inventory.\n'
    return
  done < <(jq -r '._meta.hostvars | keys[]' <<<"$inventory_json" | sort)
  return 1 # NetBox data may be stale; use the protected fallback.
}

resolve_proxmox_target() {
  local fallback_inventory=$PROXMOX_VGPU_INVENTORY resolver_output reason

  if [[ -n "$NETBOX_URL$NETBOX_TOKEN" ]]; then
    if [[ -n "$NETBOX_URL" && -n "$NETBOX_TOKEN" ]]; then
      mkdir -p "$(dirname -- "$NETBOX_VGPU_INVENTORY")"
      cat > "$NETBOX_VGPU_INVENTORY" <<EOF
plugin: netbox.netbox.nb_inventory
api_endpoint: "$NETBOX_URL"
token: "$NETBOX_TOKEN"
validate_certs: true
virtual_machines: false
device_query_filters:
  - role: proxmox_node
  - platform: proxmox-ve
  - status: active
vm_query_filters:
  - name: __no_vgpu_virtual_machines__
group_by: []
groups:
  proxmox_vgpu: true
EOF
      if resolver_output=$(NETBOX_API="$NETBOX_URL" NETBOX_TOKEN="$NETBOX_TOKEN" ansible-inventory \
        -i "$NETBOX_VGPU_INVENTORY" --list); then
        if [[ $(jq '._meta.hostvars | length' <<<"$resolver_output") -gt 0 ]]; then
          PROXMOX_VGPU_INVENTORY=$NETBOX_VGPU_INVENTORY
          if select_proxmox_target "$resolver_output"; then
            return
          fi
          reason='no online NetBox node passed NVIDIA GPU discovery'
        else
          reason='no active NetBox Proxmox nodes'
        fi
      else
        reason=$(netbox_failure_reason "$resolver_output")
      fi
    else
      reason='configuration incomplete'
    fi
    printf 'NetBox resolution failed (%s); using protected local inventory.\n' "$reason"
  fi

  PROXMOX_VGPU_INVENTORY=$fallback_inventory
  require_value PROXMOX_VGPU_NODE 'Protected Proxmox node name'
  require_value PROXMOX_SSH_TARGET 'Proxmox SSH target or protected SSH alias'
  resolver_output=$(ansible-inventory -i "$PROXMOX_VGPU_INVENTORY" --list) || fail "Could not read the protected fallback inventory."
  candidate=$(jq -r --arg node "$PROXMOX_VGPU_NODE" --arg target "$PROXMOX_SSH_TARGET" '
    [._meta.hostvars | to_entries[] |
      select(.key == $node or ((.value.ansible_host // .key) == $target)) | .key] |
    if length == 1 then .[0] else error("fallback inventory does not identify exactly one Proxmox host") end
  ' <<<"$resolver_output") || fail "fallback inventory does not identify exactly one Proxmox host"
  write_scoped_proxmox_inventory "$candidate" "$resolver_output"
  PROXMOX_VGPU_INVENTORY=$SCOPED_PROXMOX_VGPU_INVENTORY
  printf 'Using protected local inventory for %s.\n' "$PROXMOX_VGPU_NODE"
}

prompt_value() {
  local label=$1 default=${2:-} value
  while :; do
    if [[ -n "$default" ]]; then
      read -r -p "$label [$default]: " value || fail "No value supplied for $label."
      value=${value:-$default}
    else
      read -r -p "$label: " value || fail "No value supplied for $label."
    fi
    [[ -n "$value" ]] && { printf '%s' "$value"; return; }
    printf '%s is required.\n' "$label" >&2
  done
}

prompt_pattern() {
  local label=$1 pattern=$2 default=${3:-} value
  while :; do
    value=$(prompt_value "$label" "$default")
    [[ "$value" =~ $pattern ]] && { printf '%s' "$value"; return; }
    printf '%s has an invalid format.\n' "$label" >&2
  done
}

prompt_numbered_choice() {
  local label=$1 options=$2 choice index
  local -a values
  while IFS= read -r choice; do
    [[ -n "$choice" ]] && values+=("$choice")
  done <<<"$options"
  for index in "${!values[@]}"; do
    printf '[%d] %s\n' "$((index + 1))" "${values[index]}" >&2
  done
  while :; do
    read -r -p "$label [1-${#values[@]}]: " choice || fail "No value supplied for $label."
    [[ "$choice" =~ ^[0-9]+$ ]] && ((choice >= 1 && choice <= ${#values[@]})) && {
      printf '%s' "${values[choice - 1]}"
      return
    }
    printf 'Select a number from 1 to %d.\n' "${#values[@]}" >&2
  done
}

prompt_secret() {
  local label=$1 value
  while :; do
    read -r -s -p "$label: " value || fail "No value supplied for $label."
    printf '\n' >&2
    [[ -n "$value" ]] && { printf '%s' "$value"; return; }
    printf '%s is required.\n' "$label" >&2
  done
}

yaml_quote() {
  local value=${1//\'/\'\'}
  printf "'%s'" "$value"
}

hcl_quote() {
  local value=${1//\\/\\\\}
  value=${value//\"/\\\"}
  printf '"%s"' "$value"
}

sha256_file() {
  local artifact=$1 checksum
  if command -v shasum >/dev/null 2>&1; then
    checksum=$(shasum -a 256 "$artifact" | awk '{print $1}')
  elif command -v sha256sum >/dev/null 2>&1; then
    checksum=$(sha256sum "$artifact" | awk '{print $1}')
  else
    fail "Install shasum or sha256sum to calculate the NVIDIA vGPU Manager SHA-256."
  fi
  [[ "$checksum" =~ ^[[:xdigit:]]{64}$ ]] || fail "Could not calculate a SHA-256 for $artifact"
  printf '%s' "$checksum"
}

yaml_scalar() {
  local file=$1 key=$2 value
  value=$(sed -nE "s/^[[:space:]]*${key}:[[:space:]]*//p" "$file" | head -n 1)
  value=${value#\'}
  value=${value%\'}
  value=${value#\"}
  value=${value%\"}
  [[ -n "$value" ]] || fail "Missing $key in $file"
  printf '%s' "$value"
}

driver_branch_from_artifact() {
  local artifact=$1 name
  name=$(basename "$artifact")
  [[ "$name" =~ -([0-9]+)\.[0-9]+\.[0-9]+-(vgpu-kvm|grid)\.run$ ]] || fail "Cannot derive the vGPU branch from artifact name: $artifact"
  printf '%s' "${BASH_REMATCH[1]}"
}

manager_version_from_artifact() {
  local artifact=$1 name
  name=$(basename "$artifact")
  [[ "$name" =~ -([0-9]+\.[0-9]+\.[0-9]+)-(vgpu-kvm|grid)\.run$ ]] || fail "Cannot derive the vGPU Manager version from artifact name: $artifact"
  printf '%s' "${BASH_REMATCH[1]}"
}

warn_unvalidated_host_compatibility() {
  local artifact kernel manager_version
  artifact=$(yaml_scalar "$PROXMOX_VGPU_HOST_VARS" proxmox_vgpu_host_manager_path)
  manager_version=$(manager_version_from_artifact "$artifact")
  kernel=$(safe_sudo_value host-kernel-release)
  [[ "$kernel" =~ ^[[:alnum:]._-]+$ ]] || fail "Could not discover a valid Proxmox kernel version from $PROXMOX_SSH_TARGET"

  case "$kernel:$manager_version" in
    7.0.2-6-pve:580.159.01|7.0.14-12-pve:595.91.04)
      printf 'Proxmox documents this vGPU Manager/kernel pair as tested: %s / %s\n' "$kernel" "$manager_version"
      ;;
    *)
      printf 'WARNING: Unvalidated Proxmox vGPU Manager/kernel pair: %s / %s. See docs/vgpu-pve7-manager-research.md before proceeding.\n' "$kernel" "$manager_version" >&2
      ;;
  esac
}

discover_proxmox_version() {
  local version
  version=$(safe_sudo_value host-pve-version | head -n 1)
  [[ -n "$version" ]] || fail "Could not discover the Proxmox version from $PROXMOX_SSH_TARGET"
  printf '%s' "$version"
}

discover_pve_node() {
  local node
  node=$(safe_sudo_value host-shortname)
  [[ "$node" =~ ^[[:alnum:]_.-]+$ ]] || fail "Could not discover a valid Proxmox node name from $PROXMOX_SSH_TARGET"
  printf '%s' "$node"
}

generate_mdev_uuid() {
  local uuid
  if command -v uuidgen >/dev/null 2>&1; then
    uuid=$(uuidgen)
  else
    uuid=$(python3 -c 'import uuid; print(uuid.uuid4())')
  fi
  [[ "$uuid" =~ ^[[:xdigit:]-]{36}$ ]] || fail "Could not generate a mediated-device UUID"
  printf '%s' "$uuid" | tr '[:upper:]' '[:lower:]'
}

write_new_private_file() {
  local destination=$1 directory base temporary
  directory=$(dirname "$destination")
  base=$(basename "$destination")
  if [[ -e "$destination" || -L "$destination" ]]; then
    fail "Refusing to overwrite existing protected input: $destination"
  fi
  [[ -d "$directory" ]] || (umask 077; mkdir -p "$directory")
  temporary=$(mktemp "$directory/.${base}.tmp.XXXXXX")
  chmod 600 "$temporary"
  cat >"$temporary"
  if ! ln "$temporary" "$destination"; then
    rm -f "$temporary"
    fail "Refusing to overwrite protected input created concurrently: $destination"
  fi
  rm -f "$temporary"
}

collect_inventory() {
  local destination=$1 host user
  host=$(prompt_pattern 'Proxmox inventory host or SSH alias' '^[[:alnum:]_.:-]+$')
  user=$(prompt_pattern 'Ansible SSH user' '^[[:alnum:]_.-]+$' root)
  write_new_private_file "$destination" <<EOF
[proxmox_vgpu]
$host ansible_user=$user
EOF
}

collect_host_vars() {
  local destination=$1 manager sha256
  manager=$(prompt_pattern 'Absolute NVIDIA vGPU Manager artifact path' '^/')
  while [[ ! -r "$manager" ]]; do
    printf 'NVIDIA vGPU Manager artifact is unreadable: %s\n' "$manager" >&2
    manager=$(prompt_pattern 'Absolute NVIDIA vGPU Manager artifact path' '^/')
  done
  sha256=$(sha256_file "$manager")
  printf 'Calculated NVIDIA vGPU Manager SHA-256: %s\n' "$sha256"
  write_new_private_file "$destination" <<EOF
proxmox_vgpu_host_manager_path: $(yaml_quote "$manager")
proxmox_vgpu_host_manager_sha256: $(yaml_quote "$sha256")
EOF
}

discover_dkms_version() {
  local status versions
  printf '+ '
  printf '%q ' env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible "${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}" -i "$PROXMOX_VGPU_INVENTORY" all -b -m ansible.builtin.command -a 'dkms status -m nvidia' -o
  printf '\n'
  status=$(env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible "${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}" -i "$PROXMOX_VGPU_INVENTORY" all -b -m ansible.builtin.command -a 'dkms status -m nvidia' -o)
  printf '%s\n' "$status"
  versions=$(printf '%s\n' "$status" | sed -nE 's#.*nvidia/([^,[:space:]]+).*#\1#p' | sort -u)
  [[ -n "$versions" && "$versions" != *$'\n'* ]] || fail "Expected exactly one installed NVIDIA DKMS version; found: ${versions:-none}"
  DKMS_VERSION=$versions
  printf 'Discovered NVIDIA vGPU Manager DKMS version: %s\n' "$DKMS_VERSION"
}

write_discovered_unlock_vars() {
  local existing
  if [[ -r "$PROXMOX_VGPU_UNLOCK_VARS" ]]; then
    existing=$(sed -nE 's/^[[:space:]]*proxmox_vgpu_unlock_dkms_version:[[:space:]]*//p' "$PROXMOX_VGPU_UNLOCK_VARS" | head -n 1)
    existing=${existing#\'}
    existing=${existing%\'}
    existing=${existing#\"}
    existing=${existing%\"}
    [[ "$existing" == "$DKMS_VERSION" ]] || fail "PROXMOX_VGPU_UNLOCK_VARS does not match installed DKMS version $DKMS_VERSION: $PROXMOX_VGPU_UNLOCK_VARS"
    return
  fi
  [[ ! -e "$PROXMOX_VGPU_UNLOCK_VARS" && ! -L "$PROXMOX_VGPU_UNLOCK_VARS" ]] || fail "PROXMOX_VGPU_UNLOCK_VARS is unreadable and will not be overwritten: $PROXMOX_VGPU_UNLOCK_VARS"
  write_new_private_file "$PROXMOX_VGPU_UNLOCK_VARS" <<EOF
proxmox_vgpu_unlock_dkms_version: $(yaml_quote "$DKMS_VERSION")
EOF
  printf 'Wrote discovered DKMS version to %s\n' "$PROXMOX_VGPU_UNLOCK_VARS"
}

discover_mdev_inputs() {
  local candidates types parent
  safe_sudo_capture mdevctl-list-parents
  candidates=''
  while IFS= read -r parent; do
    [[ "$parent" =~ ^[[:xdigit:]]{4}:[[:xdigit:]]{2}:[[:xdigit:]]{2}\.[[:xdigit:]]$ ]] || continue
    safe_sudo_capture lspci-numeric "$parent"
    [[ "$CAPTURED_OUTPUT" == *'[10de:'* ]] && candidates+="$parent"$'\n'
  done <<< "$CAPTURED_OUTPUT"
  candidates=$(printf '%s' "$candidates" | sed '/^$/d' | sort -u)
  [[ -n "$candidates" ]] || fail "No NVIDIA mediated-device parent is exposed; NVIDIA vGPU Manager must be operational before mdev discovery."
  if [[ "$candidates" != *$'\n'* ]]; then
    DISCOVERED_MDEV_PARENT=$candidates
  else
    printf 'Multiple NVIDIA mdev parents found:\n%s\n' "$candidates" >&2
    DISCOVERED_MDEV_PARENT=$(prompt_pattern 'Mediated-device parent PCI address' '^[[:xdigit:].:]+$')
  fi
  safe_sudo_capture mdevctl-types "$DISCOVERED_MDEV_PARENT"
  types=$(printf '%s\n' "$CAPTURED_OUTPUT" | sed -nE 's/^[[:space:]]*(nvidia-[[:alnum:]_.-]+)[[:space:]]*$/\1/p' | sort -u)
  if [[ -n "$types" && "$types" != *$'\n'* ]]; then
    DISCOVERED_MDEV_TYPE=$types
  else
    local configured_type=''
    if [[ -r "$PROXMOX_VGPU_MDEV_VARS" ]]; then
      configured_type=$(sed -nE 's/^[[:space:]]*proxmox_vgpu_mdev_type:[[:space:]]*//p' "$PROXMOX_VGPU_MDEV_VARS" | head -n 1)
      configured_type=${configured_type#\'}
      configured_type=${configured_type%\'}
      configured_type=${configured_type#\"}
      configured_type=${configured_type%\"}
    fi
    if [[ "$types" == *$'\n'"$configured_type"$'\n'* || "$types" == "$configured_type" || "$types" == "$configured_type"$'\n'* || "$types" == *$'\n'"$configured_type" ]]; then
      DISCOVERED_MDEV_TYPE=$configured_type
    else
      [[ -n "$types" ]] && printf 'Multiple NVIDIA vGPU profiles found; select its number:\n' >&2
      DISCOVERED_MDEV_TYPE=$(prompt_numbered_choice 'Mediated-device profile type' "$types")
    fi
  fi
  safe_sudo_capture lspci-numeric "$DISCOVERED_MDEV_PARENT"
  DISCOVERED_GPU_MODEL=$CAPTURED_OUTPUT
  [[ -n "$DISCOVERED_GPU_MODEL" ]] || fail "Could not discover the GPU model for $DISCOVERED_MDEV_PARENT"
  printf 'Discovered GPU: %s\nDiscovered vGPU parent: %s\nDiscovered vGPU profile: %s\n' "$DISCOVERED_GPU_MODEL" "$DISCOVERED_MDEV_PARENT" "$DISCOVERED_MDEV_TYPE"
}

collect_mdev_vars() {
  local destination=$1 parent type uuid
  parent=${DISCOVERED_MDEV_PARENT:-$(prompt_pattern 'Mediated-device parent PCI address' '^[[:xdigit:].:]+$')}
  type=${DISCOVERED_MDEV_TYPE:-$(prompt_value 'Mediated-device profile type')}
  uuid=$(generate_mdev_uuid)
  printf 'Generated mediated-device UUID: %s\n' "$uuid"
  write_new_private_file "$destination" <<EOF
proxmox_vgpu_mdev_parent: $(yaml_quote "$parent")
proxmox_vgpu_mdev_type: $(yaml_quote "$type")
proxmox_vgpu_mdev_uuid: $(yaml_quote "$uuid")
EOF
}

collect_compatibility_manifest() {
  local destination=$1 gpu profile proxmox host_branch talos_version kernel guest_branch reference driver driver_sha nvenc talos_url talos_revision extensions_url extensions_revision registry patch_source patch_revision patch_sha manager
  gpu=${DISCOVERED_GPU_MODEL:-$(prompt_value 'GPU model')}
  profile=${DISCOVERED_MDEV_TYPE:-$(prompt_value 'vGPU profile')}
  proxmox=$(discover_proxmox_version)
  manager=$(yaml_scalar "$PROXMOX_VGPU_HOST_VARS" proxmox_vgpu_host_manager_path)
  host_branch=$(driver_branch_from_artifact "$manager")
  talos_version=$(prompt_value 'Talos version')
  kernel=$(prompt_value 'Talos kernel')
  driver=$(prompt_pattern 'Absolute guest driver artifact path' '^/')
  while [[ ! -r "$driver" ]]; do
    printf 'Guest vGPU driver artifact is unreadable: %s\n' "$driver" >&2
    driver=$(prompt_pattern 'Absolute guest driver artifact path' '^/')
  done
  driver_sha=$(sha256_file "$driver")
  guest_branch=$(driver_branch_from_artifact "$driver")
  [[ "$guest_branch" == "$host_branch" ]] || fail "Host vGPU branch $host_branch does not match guest vGPU branch $guest_branch"
  printf 'Calculated guest driver SHA-256: %s\n' "$driver_sha"
  reference=$(prompt_pattern 'HTTPS compatibility reference' '^https://')
  nvenc=$(prompt_pattern 'Enable NVENC patch (true or false)' '^(true|false)$' false)
  talos_url=$(prompt_pattern 'Protected Talos fork HTTPS URL' '^https://')
  talos_revision=$(prompt_pattern 'Talos fork 40-character revision' '^[[:xdigit:]]{40}$')
  extensions_url=$(prompt_pattern 'Protected extensions fork HTTPS URL' '^https://')
  extensions_revision=$(prompt_pattern 'Extensions fork 40-character revision' '^[[:xdigit:]]{40}$')
  registry=$(prompt_value 'Builder registry')
  if [[ "$nvenc" == true ]]; then
    patch_source=$(prompt_pattern 'NVENC patch HTTPS URL' '^https://')
    patch_revision=$(prompt_value 'NVENC patch revision')
    patch_sha=$(prompt_pattern 'NVENC patch SHA-256' '^[[:xdigit:]]{64}$')
  fi
  write_new_private_file "$destination" <<EOF
# Generated interactively by vgpu-e2e-runbook.sh; keep outside Git.
gpu_model: $(yaml_quote "$gpu")
vgpu_profile: $(yaml_quote "$profile")
proxmox_version: $(yaml_quote "$proxmox")
host_vgpu_manager_branch: $(yaml_quote "$host_branch")
talos_version: $(yaml_quote "$talos_version")
talos_kernel: $(yaml_quote "$kernel")
guest_driver_branch: $(yaml_quote "$guest_branch")
license_reviewed: true
compatibility_reference: $(yaml_quote "$reference")
extension_source: 'protected Talos/extensions forks'
guest_driver_artifact_path: $(yaml_quote "$driver")
guest_driver_artifact_sha256: $(yaml_quote "$driver_sha")
nvenc_patch_enabled: $nvenc
talos_source_url: $(yaml_quote "$talos_url")
talos_source_revision: $(yaml_quote "$talos_revision")
extensions_source_url: $(yaml_quote "$extensions_url")
extensions_source_revision: $(yaml_quote "$extensions_revision")
builder_workspace: $(yaml_quote "$VGPU_PRIVATE_DIR/talos-vgpu-builder")
builder_registry: $(yaml_quote "$registry")
build_result_path: $(yaml_quote "$VGPU_PRIVATE_DIR/talos-vgpu-builder/result.json")
extension_output_path: $(yaml_quote "$VGPU_BUILD_RECORD")
EOF
  if [[ "$nvenc" == true ]]; then
    cat >>"$destination" <<EOF
nvenc_patch_source: $(yaml_quote "$patch_source")
nvenc_patch_revision: $(yaml_quote "$patch_revision")
nvenc_patch_sha256: $(yaml_quote "$patch_sha")
EOF
  fi
}

collect_tfvars() {
  local destination=$1 endpoint token insecure node template vm name parent type
  endpoint=$(prompt_pattern 'Proxmox API HTTPS endpoint' '^https://')
  token=$(prompt_secret 'Proxmox API token')
  insecure=$(prompt_pattern 'Allow insecure Proxmox TLS (true or false)' '^(true|false)$' false)
  node=$(discover_pve_node)
  template=$(prompt_pattern 'Talos template VM ID' '^[0-9]+$')
  vm=$(prompt_pattern 'Disposable vGPU VM ID' '^[0-9]+$')
  name=$(prompt_value 'Disposable vGPU VM name' vgpu-talos-test)
  parent=$(yaml_scalar "$PROXMOX_VGPU_MDEV_VARS" proxmox_vgpu_mdev_parent)
  type=$(yaml_scalar "$PROXMOX_VGPU_MDEV_VARS" proxmox_vgpu_mdev_type)
  write_new_private_file "$destination" <<EOF
proxmox_endpoint = $(hcl_quote "$endpoint")
proxmox_api_token = $(hcl_quote "$token")
proxmox_insecure = $insecure
vgpu_test_apply = true
vgpu_test_confirmation = "apply-disposable-vgpu-test"
vgpu_test_node_name = $(hcl_quote "$node")
vgpu_test_template_vm_id = $template
vgpu_test_vm_id = $vm
vgpu_test_vm_name = $(hcl_quote "$name")
# ponytail: the Proxmox provider's mdev field expects the profile type, not an mdevctl UUID.
vgpu_mdev_uuid = $(hcl_quote "$type")
vgpu_parent_pci_device = $(hcl_quote "$parent")
EOF
}

ensure_input_file() {
  local name=$1 description=$2 collector=$3 path
  path=${!name}
  while :; do
    [[ -r "$path" ]] && return
    if [[ -e "$path" || -L "$path" ]]; then
      if ! is_interactive; then
        fail "$name is unreadable: $path. Set $name to a readable protected file."
      fi
      printf '%s is unreadable and will not be overwritten: %s\n' "$name" "$path" >&2
      path=$(prompt_value "New protected path for $description")
      printf -v "$name" '%s' "$path"
      continue
    fi
    if ! is_interactive; then
      fail "$name is missing: $path. Create it first or set $name to a readable protected file."
    fi
    header "collect $description"
    "$collector" "$path"
    return
  done
}

collect_initial_input_files() {
  ensure_input_file PROXMOX_VGPU_INVENTORY 'Proxmox inventory' collect_inventory
  ensure_input_file PROXMOX_VGPU_HOST_VARS 'vGPU host variables' collect_host_vars
}

collect_post_host_input_files() {
  ensure_input_file PROXMOX_VGPU_MDEV_VARS 'vGPU mediated-device variables' collect_mdev_vars
  ensure_input_file VGPU_COMPAT_MANIFEST 'vGPU compatibility manifest' collect_compatibility_manifest
  ensure_input_file VGPU_TFVARS 'OpenTofu vGPU variables' collect_tfvars
}

run() {
  printf '+ '
  printf '%q ' "$@"
  printf '\n'
  "$@"
}

safe_sudo_remote() {
  local command
  printf -v command '%q ' sudo -n /usr/local/sbin/safe-sudo "$@"
  printf '+ safe-sudo %q\n' "$1"
  ssh "$PROXMOX_SSH_TARGET" "$command"
}

safe_sudo_capture() {
  local command
  printf -v command '%q ' sudo -n /usr/local/sbin/safe-sudo "$@"
  printf '+ safe-sudo %q\n' "$1"
  CAPTURED_OUTPUT=$(ssh "$PROXMOX_SSH_TARGET" "$command")
  [[ -z "$CAPTURED_OUTPUT" ]] || printf '%s\n' "$CAPTURED_OUTPUT"
}

safe_sudo_value() {
  local command
  printf -v command '%q ' sudo -n /usr/local/sbin/safe-sudo "$@"
  ssh "$PROXMOX_SSH_TARGET" "$command"
}

verify_ansible_connectivity() {
  header "Verify Ansible SSH connectivity"
  if ! run env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible -i "$PROXMOX_VGPU_INVENTORY" all -m ansible.builtin.ping -o; then
    fail "Ansible SSH authentication failed. Load the encrypted key into ssh-agent (for example: ssh-add ~/.ssh/id_ed25519) and rerun."
  fi
}

verify_become_access() {
  [[ -n "$BECOME_PASSWORD_FILE" ]] || return 0
  header "Verify Ansible become access"
  run env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible "${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}" -i "$PROXMOX_VGPU_INVENTORY" all -b -m ansible.builtin.command -a true -o
}

capture() {
  printf '+ '
  printf '%q ' "$@"
  printf '\n'
  CAPTURED_OUTPUT=$("$@")
  [[ -z "$CAPTURED_OUTPUT" ]] || printf '%s\n' "$CAPTURED_OUTPUT"
}

header() {
  CURRENT_STAGE=$1
  printf '\n============================================================\n'
  printf 'STAGE: %s\n' "$CURRENT_STAGE"
  printf '============================================================\n'
}

record_layer() {
  local layer=$1 command=$2 reset=$3 next_gate=$4
  python3 "$REPO/scripts/vgpu_layer_evidence.py" \
    --directory "$VGPU_RCA_DIRECTORY" \
    --layer "$layer" \
    --status passed \
    --command "$command" \
    --exit-status 0 \
    --reset "$reset" \
    --next-gate "$next_gate"
}

confirm_mutation() {
  local message=$1 answer
  if [[ "$AUTO_APPROVE" == 1 ]]; then
    printf 'Explicit noninteractive approval: %s\n' "$message"
    return
  fi
  if ! is_interactive; then
    fail "$CURRENT_STAGE mutates infrastructure; rerun with VGPU_E2E_AUTO_APPROVE=1."
  fi
  read -r -p "$message [y/N] " answer
  [[ "$answer" =~ ^[Yy]([Ee][Ss])?$ ]] || fail "Operator declined $CURRENT_STAGE."
}

confirm_optional_mutation() {
  local message=$1 answer
  if [[ "$AUTO_APPROVE" == 1 ]]; then
    printf 'Explicit noninteractive approval: %s\n' "$message"
    return
  fi
  if ! is_interactive; then
    fail "$CURRENT_STAGE mutates infrastructure; rerun with VGPU_E2E_AUTO_APPROVE=1."
  fi
  read -r -p "$message [y/N] " answer
  [[ "$answer" =~ ^[Yy]([Ee][Ss])?$ ]]
}

run_diagnostic() {
  printf '+ diagnostic: '
  printf '%q ' "$@"
  printf '\n'
  "$@" || true
}

diagnostics() {
  set +e
  printf '\n--- Failure diagnostics (read-only) ---\n'
  if ((KUBERNETES_CHECKPOINT_REACHED)); then
    if command -v kubectl >/dev/null 2>&1; then
      run_diagnostic kubectl -n "$FLUX_NAMESPACE" get kustomizations.kustomize.toolkit.fluxcd.io
    fi
    if command -v kubectl >/dev/null 2>&1 && [[ -n ${K8S_NODE:-} ]]; then
      run_diagnostic kubectl -n "$VGPU_NAMESPACE" get pods -o wide
      run_diagnostic kubectl -n "$VGPU_NAMESPACE" logs daemonset/nvidia-device-plugin --tail=100
      run_diagnostic kubectl describe node "$K8S_NODE"
    fi
    if command -v talosctl >/dev/null 2>&1 && [[ -n ${TALOS_NODE:-} && -n ${TALOSCONFIG:-} ]]; then
      run_diagnostic talosctl --talosconfig "$TALOSCONFIG" --nodes "$TALOS_NODE" get extensions
      run_diagnostic talosctl --talosconfig "$TALOSCONFIG" --nodes "$TALOS_NODE" read /proc/driver/nvidia/version
    fi
  fi
  if command -v ansible >/dev/null 2>&1 && [[ -r "$PROXMOX_VGPU_INVENTORY" ]]; then
    run_diagnostic env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible "${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}" -i "$PROXMOX_VGPU_INVENTORY" all -b -m ansible.builtin.shell -a 'journalctl -u nvidia-vgpud -u nvidia-vgpu-mgr -b --no-pager -n 100; mdevctl types; mdevctl list --defined' -o
  fi
}

on_error() {
  local rc=$?
  trap - ERR
  printf '\nCHECKPOINT FAILED: %s\n' "$CURRENT_STAGE" >&2
  python3 "$REPO/scripts/vgpu_layer_evidence.py" \
    --directory "$VGPU_RCA_DIRECTORY" \
    --layer "${CURRENT_STAGE// /-}" \
    --status failed \
    --command "$CURRENT_STAGE" \
    --exit-status "$rc" \
    --reset protected-reset-required \
    --next-gate stop-and-diagnose || true
  diagnostics
  if ((GUEST_CHECKPOINT_REACHED)); then
    if is_interactive; then
      read -r -p 'Restore the disposable VM snapshot using the protected procedure now? [y/N] ' _answer
    fi
    printf 'The script never rolls back the Proxmox host. Restore the disposable VM snapshot manually for Talos or Flux failures.\n' >&2
  fi
  exit "$rc"
}
trap on_error ERR

header "controller prerequisites"
[[ -d "$REPO" ]] || fail "REPO is not a directory: $REPO"
cd "$REPO"
mkdir -p "$TF_DATA_DIR" "$(dirname "$VGPU_TOFU_STATE")" "$(dirname "$VGPU_TOFU_PLAN")"
resolve_proxmox_target
prepare_proxmox_endpoint
unset NETBOX_TOKEN
collect_initial_input_files
if ((COLLECT_INPUTS)); then
  printf 'Host-independent protected inputs are present; mdev, compatibility, and Tofu inputs are discovered after the Manager stage. No deployment commands were run.\n'
  exit 0
fi
require_file PROXMOX_VGPU_INVENTORY 'Protected Proxmox inventory path'
PROXMOX_VGPU_INVENTORY=$(absolute_file_path "$PROXMOX_VGPU_INVENTORY")
require_file PROXMOX_VGPU_HOST_VARS 'Protected vGPU host variables path'
for command in ansible ansible-playbook tofu flux kubectl talosctl python3 ssh; do
  command -v "$command" >/dev/null 2>&1 || fail "Required command is unavailable: $command"
done
run git diff --check
flux bootstrap --help >/dev/null 2>&1 || fail "The installed flux command is not the Flux CD CLI. Install Flux CD CLI before continuing."
verify_ansible_connectivity
verify_become_access
record_layer protected-input-inventory-validation ansible-read-only none proxmox-vgpu-host

header "review Proxmox vGPU Manager compatibility"
warn_unvalidated_host_compatibility

header "configure Proxmox vGPU host"
confirm_mutation 'Apply the guarded Proxmox host changes and reboot?'
run env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible-playbook "${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}" -i "$PROXMOX_VGPU_INVENTORY" playbooks/proxmox-vgpu.yml \
  -e "proxmox_vgpu_inventory=$PROXMOX_VGPU_INVENTORY" \
  -e @"$PROXMOX_VGPU_HOST_VARS" \
  -e proxmox_vgpu_host_apply=true \
  -e proxmox_vgpu_host_reboot=true \
  -e proxmox_vgpu_host_confirmation=apply-proxmox-vgpu-host

if [[ "$APPLY_UNLOCK" == 1 ]]; then
  header "optional Proxmox vGPU unlock"
  if confirm_optional_mutation 'Apply the self-supported DualCoder vGPU unlock changes and reboot if required?'; then
    header "discover installed vGPU Manager DKMS version"
    discover_dkms_version
    write_discovered_unlock_vars

    header "apply Proxmox vGPU unlock"
    run env ANSIBLE_INJECT_FACTS_AS_VARS=False ansible-playbook "${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}" -i "$PROXMOX_VGPU_INVENTORY" playbooks/proxmox-vgpu.yml \
      -e "proxmox_vgpu_inventory=$PROXMOX_VGPU_INVENTORY" \
      -e @"$PROXMOX_VGPU_UNLOCK_VARS" \
      -e proxmox_vgpu_unlock_apply=true \
      -e proxmox_vgpu_unlock_reboot=true \
      -e proxmox_vgpu_unlock_confirmation=apply-proxmox-vgpu-unlock
  else
    printf 'Skipped optional self-supported DualCoder vGPU unlock.\n'
  fi
else
  printf 'Skipping optional self-supported DualCoder vGPU unlock; rerun with --apply-unlock to request it.\n'
fi
record_layer proxmox-vgpu-host ansible-proxmox-vgpu protected-host-reset mdev-profile

header "discover Proxmox GPU and mdev inputs"
discover_mdev_inputs
collect_post_host_input_files
require_file PROXMOX_VGPU_MDEV_VARS 'Protected vGPU mdev variables path'
require_file VGPU_COMPAT_MANIFEST 'Protected compatibility manifest path'
require_file VGPU_TFVARS 'Protected OpenTofu vGPU variables path'
run tofu -chdir="$REPO/tofu/vgpu-test" init -backend=false -input=false

header "offline compatibility validation"
run python3 tests/validate_vgpu_compatibility_manifest.py "$VGPU_COMPAT_MANIFEST"
run python3 talos/vgpu-extension/build.py --dry-run "$VGPU_COMPAT_MANIFEST"

header "build immutable Talos vGPU artifacts"
confirm_mutation 'Build and push the protected Talos kernel, extension, and installer?'
run python3 talos/vgpu-extension/build.py "$VGPU_COMPAT_MANIFEST"
record_layer immutable-talos-build talos-vgpu-build protected-artifact-cleanup clean-template

header "resolve Talos QEMU-agent boot ISO"
talos_iso_args=(--output "$TALOS_INSTALLER_ISO")
if [[ -n "$TALOS_ISO_FILE" ]]; then
  require_file TALOS_ISO_FILE 'Alternate Talos ISO file'
  talos_iso_args+=(--file "$TALOS_ISO_FILE")
elif [[ -n "$TALOS_ISO_VERSION" ]]; then
  talos_iso_args+=(--version "$TALOS_ISO_VERSION")
fi
run python3 scripts/resolve_talos_iso.py "${talos_iso_args[@]}"

header "build clean Talos installer template"
require_file TALOS_INSTALLER_ISO 'Resolved Talos installer ISO'
confirm_mutation 'Create the clean installer-only Talos template?'
run python3 talos/vgpu-extension/template.py \
  --ssh-target "$PROXMOX_SSH_TARGET" \
  --installer-iso "$TALOS_INSTALLER_ISO" \
  --disk-storage "$TALOS_TEMPLATE_STORAGE" \
  --output "$TALOS_TEMPLATE_ID_FILE" \
  --next-vm-id-output "$VGPU_TEST_VM_ID_FILE" \
  --apply \
  --confirmation build-clean-talos-installer-template
require_file TALOS_TEMPLATE_ID_FILE 'Generated Talos template ID'
TALOS_TEMPLATE_VM_ID=$(tr -d '[:space:]' < "$TALOS_TEMPLATE_ID_FILE")
[[ "$TALOS_TEMPLATE_VM_ID" =~ ^[1-9][0-9]*$ ]] || fail 'Generated Talos template ID is invalid.'
require_file VGPU_TEST_VM_ID_FILE 'Generated disposable VM ID'
VGPU_TEST_VM_ID=$(tr -d '[:space:]' < "$VGPU_TEST_VM_ID_FILE")
[[ "$VGPU_TEST_VM_ID" =~ ^[1-9][0-9]*$ && "$VGPU_TEST_VM_ID" != "$TALOS_TEMPLATE_VM_ID" ]] || fail 'Generated disposable VM ID is invalid or collides with the template.'

header "validate Proxmox mediated-device profile"
printf 'Proxmox VM will own the selected mediated device; persistent mdevctl definitions are not used for one-slot profiles.\n'
safe_sudo_remote vgpu-host-ready
record_layer mdev-profile-validation mdevctl-types mdev-cleanup immutable-talos-build

header "plan disposable vGPU VM"
printf 'The protected tfvars must set vgpu_test_apply=true and vgpu_test_confirmation=apply-disposable-vgpu-test.\n'
run tofu -chdir="$REPO/tofu/vgpu-test" init -backend=false -input=false
run tofu -chdir="$REPO/tofu/vgpu-test" validate
run tofu -chdir="$REPO/tofu/vgpu-test" plan -input=false -state="$VGPU_TOFU_STATE" -var-file="$VGPU_TFVARS" -var-file="$PROXMOX_ENDPOINT_TFVARS" -var="vgpu_test_node_name=$PROXMOX_VGPU_NODE" -var="vgpu_test_template_vm_id=$TALOS_TEMPLATE_VM_ID" -var="vgpu_test_vm_id=$VGPU_TEST_VM_ID" -var="vgpu_mdev_attach=false" -var="vgpu_installed_disk_boot=false" -out="$VGPU_TOFU_PLAN"
run tofu -chdir="$REPO/tofu/vgpu-test" show "$VGPU_TOFU_PLAN"

header "create disposable vGPU VM"
confirm_mutation 'Create and start the disposable Proxmox VM without a mediated device?'
run tofu -chdir="$REPO/tofu/vgpu-test" apply -input=false -state="$VGPU_TOFU_STATE" "$VGPU_TOFU_PLAN"
safe_sudo_remote qm-verify-talos-vm "$VGPU_TEST_VM_ID"
run tofu -chdir="$REPO/tofu/vgpu-test" output -state="$VGPU_TOFU_STATE" vgpu_test

header "verify clean Talos installer maintenance API"
run python3 talos/vgpu-extension/provision.py \
  --tofu-state "$VGPU_TOFU_STATE" \
  --run-directory "$VGPU_RUN_DIRECTORY" \
  --build-record "$VGPU_BUILD_RECORD" \
  --proxmox-ssh-target "$PROXMOX_SSH_TARGET" \
  --apply \
  --verify-maintenance-api
record_layer clean-installer-template talos-maintenance-api template-reset disposable-talos-install

header "provision Talos guest"
run python3 talos/vgpu-extension/provision.py \
  --tofu-state "$VGPU_TOFU_STATE" \
  --run-directory "$VGPU_RUN_DIRECTORY" \
  --build-record "$VGPU_BUILD_RECORD" \
  --proxmox-ssh-target "$PROXMOX_SSH_TARGET"
confirm_mutation 'Apply Talos configuration to the disposable vGPU VM?'
GUEST_CHECKPOINT_REACHED=1
provision_args=(python3 talos/vgpu-extension/provision.py
  --tofu-state "$VGPU_TOFU_STATE"
  --run-directory "$VGPU_RUN_DIRECTORY"
  --build-record "$VGPU_BUILD_RECORD"
  --proxmox-ssh-target "$PROXMOX_SSH_TARGET"
  --apply
  --confirmation apply-disposable-vgpu-talos)
if [[ "$VGPU_E2E_FORCE_TALOS_PROVISION" == "1" ]]; then
  provision_args+=(--force)
fi
if [[ -n "$VGPU_JOIN_MACHINE_CONFIG" ]]; then
  require_file VGPU_JOIN_MACHINE_CONFIG 'Existing-cluster Talos machine configuration path'
  require_file TALOSCONFIG 'Existing-cluster Talos client configuration path'
  provision_args+=(--join-machine-config "$VGPU_JOIN_MACHINE_CONFIG" --talosconfig "$TALOSCONFIG")
elif [[ -n "$VGPU_SECRETS" ]]; then
  require_file VGPU_SECRETS 'Protected Talos secrets path'
  provision_args+=(--secrets "$VGPU_SECRETS")
fi
run "${provision_args[@]}"
[[ -r "$VGPU_RUN_DIRECTORY/vgpu-e2e.env" ]] || fail "Talos lifecycle did not create $VGPU_RUN_DIRECTORY/vgpu-e2e.env"
# Validate the generated value before source can export it; never use ambient context.
python3 - "$VGPU_RUN_DIRECTORY/vgpu-e2e.env" "$REPO" <<'PY' || fail "KUBECONFIG must name one nonempty absolute private regular file outside the checkout."
import os
import shlex
import stat
import sys
from pathlib import Path

try:
    values = [token.split("=", 1)[1] for token in shlex.split(Path(sys.argv[1]).read_text(), comments=True) if token.startswith("KUBECONFIG=")]
    if len(values) != 1 or not values[0] or os.pathsep in values[0]:
        raise ValueError("one explicit kubeconfig is required")
    path = Path(values[0])
    metadata = path.stat()
    valid = (
        path.is_absolute() and not path.is_symlink()
        and stat.S_ISREG(metadata.st_mode) and metadata.st_size > 0
        and not metadata.st_mode & 0o077 and os.access(path, os.R_OK)
        and not path.resolve().is_relative_to(Path(sys.argv[2]).resolve())
    )
except (OSError, ValueError):
    valid = False
sys.exit(0 if valid else 1)
PY
# The lifecycle helper owns these generated values.
# shellcheck disable=SC1090,SC1091
source "$VGPU_RUN_DIRECTORY/vgpu-e2e.env"
[[ "$PVE_NODE" == "$PROXMOX_VGPU_NODE" ]] || fail "OpenTofu returned a different Proxmox node than the protected inventory."
export KUBECONFIG TALOSCONFIG TALOS_ENDPOINT TALOS_NODE K8S_NODE

header "plan exact installed-disk boot after authenticated installation"
run tofu -chdir="$REPO/tofu/vgpu-test" plan -input=false -state="$VGPU_TOFU_STATE" -var-file="$VGPU_TFVARS" -var-file="$PROXMOX_ENDPOINT_TFVARS" -var="vgpu_test_node_name=$PROXMOX_VGPU_NODE" -var="vgpu_test_template_vm_id=$TALOS_TEMPLATE_VM_ID" -var="vgpu_test_vm_id=$VGPU_TEST_VM_ID" -var="vgpu_mdev_attach=false" -var="vgpu_installed_disk_boot=true" -out="${VGPU_TOFU_PLAN}.disk-boot"
run tofu -chdir="$REPO/tofu/vgpu-test" show "${VGPU_TOFU_PLAN}.disk-boot"
confirm_mutation 'Select scsi0-only boot and cold reboot the authenticated Talos VM without a vGPU?'
run tofu -chdir="$REPO/tofu/vgpu-test" apply -input=false -state="$VGPU_TOFU_STATE" "${VGPU_TOFU_PLAN}.disk-boot"

header "verify Talos installed-disk boot before vGPU attachment"
safe_sudo_remote qm-cold-reboot "$VGPU_VM_ID"
run python3 talos/vgpu-extension/provision.py \
  --tofu-state "$VGPU_TOFU_STATE" \
  --run-directory "$VGPU_RUN_DIRECTORY" \
  --build-record "$VGPU_BUILD_RECORD" \
  --proxmox-ssh-target "$PROXMOX_SSH_TARGET" \
  --talosconfig "$TALOSCONFIG" \
  --apply \
  --verify-installed-disk-boot

header "attach the vGPU profile and cold reboot"
confirm_mutation 'Attach the selected vGPU profile and cold reboot the validated Talos VM?'
run tofu -chdir="$REPO/tofu/vgpu-test" plan -input=false -state="$VGPU_TOFU_STATE" -var-file="$VGPU_TFVARS" -var-file="$PROXMOX_ENDPOINT_TFVARS" -var="vgpu_test_node_name=$PROXMOX_VGPU_NODE" -var="vgpu_test_template_vm_id=$TALOS_TEMPLATE_VM_ID" -var="vgpu_test_vm_id=$VGPU_TEST_VM_ID" -var="vgpu_qemu_agent_enabled=true" -var="vgpu_mdev_attach=true" -var="vgpu_installed_disk_boot=true" -out="$VGPU_TOFU_PLAN"
run tofu -chdir="$REPO/tofu/vgpu-test" apply -input=false -state="$VGPU_TOFU_STATE" "$VGPU_TOFU_PLAN"
safe_sudo_remote qm-cold-reboot "$VGPU_VM_ID"
run talosctl --talosconfig "$TALOSCONFIG" --endpoints "$TALOS_ENDPOINT" --nodes "$TALOS_NODE" health --wait-timeout=10m
KUBERNETES_CHECKPOINT_REACHED=1
run talosctl --talosconfig "$TALOSCONFIG" --nodes "$TALOS_NODE" get extensions
run talosctl --talosconfig "$TALOSCONFIG" --nodes "$TALOS_NODE" read /proc/driver/nvidia/version

header "upgrade the GPU-backed guest to the final toolkit installer"
confirm_mutation 'Upgrade only the disposable Talos VM to the final toolkit installer while preserving cluster state?'
run python3 talos/vgpu-extension/provision.py \
  --tofu-state "$VGPU_TOFU_STATE" \
  --run-directory "$VGPU_RUN_DIRECTORY" \
  --build-record "$VGPU_BUILD_RECORD" \
  --proxmox-ssh-target "$PROXMOX_SSH_TARGET" \
  --talosconfig "$TALOSCONFIG" \
  --upgrade-installer final \
  --apply \
  --confirmation apply-disposable-vgpu-talos

header "bootstrap Flux when absent"
if flux get sources git "$FLUX_SOURCE_NAME" -n "$FLUX_NAMESPACE"; then
  printf 'Flux is already bootstrapped.\n'
else
  require_value FLUX_GIT_URL 'Flux Git SSH URL'
  require_value FLUX_GIT_PRIVATE_KEY_FILE 'Flux Git private-key file'
  confirm_mutation 'Bootstrap Flux against the configured Git repository?'
  run flux bootstrap git --url="$FLUX_GIT_URL" --branch="$FLUX_GIT_BRANCH" \
    --path=kubernetes/clusters/talos --private-key-file="$FLUX_GIT_PRIVATE_KEY_FILE"
fi

header "deploy Flux vGPU test"
confirm_mutation 'Label the generated Talos node and reconcile the Flux GPU test?'
run kubectl label node "$K8S_NODE" "$VGPU_NODE_LABEL" --overwrite
capture kubectl get nodes -l "$VGPU_NODE_LABEL" -o name
[[ "$CAPTURED_OUTPUT" == "node/$K8S_NODE" ]] || fail "Expected exactly generated node/$K8S_NODE to have $VGPU_NODE_LABEL; found: ${CAPTURED_OUTPUT:-none}"
run flux reconcile source git "$FLUX_SOURCE_NAME" -n "$FLUX_NAMESPACE"
run flux wait --for=condition=ready gitrepositories "$FLUX_SOURCE_NAME" -n "$FLUX_NAMESPACE" --timeout=5m
record_layer flux-git-source flux-source-ready flux-bootstrap gpu-reconciliation
run kubectl apply -f kubernetes/clusters/talos/tests/vgpu-flux.yaml
run flux resume kustomization "$VGPU_FLUX_KUSTOMIZATION" -n "$FLUX_NAMESPACE"
run flux reconcile kustomization "$VGPU_FLUX_KUSTOMIZATION" -n "$FLUX_NAMESPACE" --with-source

header "validate GPU scheduling and smoke workload"
run kubectl -n "$VGPU_NAMESPACE" rollout status daemonset/nvidia-device-plugin --timeout=5m
capture kubectl get node "$K8S_NODE" -o 'jsonpath={.status.allocatable.nvidia\.com/gpu}'
[[ "$CAPTURED_OUTPUT" == 1 ]] || fail "Expected one allocatable NVIDIA GPU, found: ${CAPTURED_OUTPUT:-none}"
run kubectl -n "$VGPU_NAMESPACE" wait --for=condition=complete job/gpu-smoke --timeout=5m
run kubectl -n "$VGPU_NAMESPACE" get pods -o wide
capture kubectl -n "$VGPU_NAMESPACE" get pods --no-headers
POD_COUNT=$(printf '%s\n' "$CAPTURED_OUTPUT" | awk 'NF { count++ } END { print count + 0 }')
[[ "$POD_COUNT" == 2 ]] || fail "Expected exactly two Flux-reconciled pods before the smoke Job TTL, found: $POD_COUNT"
run kubectl -n "$VGPU_NAMESPACE" logs job/gpu-smoke
record_layer disposable-talos-vm gpu-smoke disposable-vm-reset metallb

header "verify MetalLB release, config, and allocation"
require_value METALLB_POOL_CIDR 'Protected NetBox-reserved MetalLB pool CIDR'
run flux reconcile kustomization metallb-config -n "$FLUX_NAMESPACE" --with-source
run flux wait --for=condition=ready kustomizations/metallb-release -n "$FLUX_NAMESPACE" --timeout=5m
run flux wait --for=condition=ready kustomizations/metallb-config -n "$FLUX_NAMESPACE" --timeout=5m
run kubectl apply -f kubernetes/clusters/talos/tests/metallb-loadbalancer.yaml
run python3 scripts/verify_metallb_allocation.py \
  --kubeconfig "$KUBECONFIG" \
  --namespace "$VGPU_NAMESPACE" \
  --service metallb-allocation \
  --pool "$METALLB_POOL_CIDR"
record_layer metallb-allocation metallb-loadbalancer-allocation metallb-test-cleanup plex-claim

header "reconcile Plex and consume its one-time claim"
run flux reconcile kustomization plex -n "$FLUX_NAMESPACE" --with-source
run flux wait --for=condition=ready kustomizations/plex -n "$FLUX_NAMESPACE" --timeout=5m
require_file PLEX_CLAIM_FILE 'Protected one-time Plex claim file'
confirm_mutation 'Consume and delete the protected Plex claim after all platform gates?'
run python3 scripts/plex_claim.py \
  --kubeconfig "$KUBECONFIG" \
  --claim-file "$PLEX_CLAIM_FILE" \
  --apply \
  --confirmation consume-plex-claim-after-platform-gates
record_layer plex-claim plex-claim-consume plex-claim-cleanup complete

printf '\nSUCCESS: Proxmox vGPU, Talos, Flux, MetalLB, and Plex claim gates completed.\n'
printf 'The script did not create a host rollback. Preserve evidence and use the protected snapshot procedure if cleanup is required.\n'
