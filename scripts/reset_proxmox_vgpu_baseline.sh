#!/usr/bin/env bash
# Reset only the disposable vGPU test stack from a Proxmox host.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: reset_proxmox_vgpu_baseline.sh --test-vm-id ID --template-vm-id ID [--builder-vm-id ID] --reboot

Run as root on the Proxmox host. This destroys the two named VMs, removes all
mdevctl definitions, uninstalls NVIDIA vGPU software through its own uninstaller,
removes the generated Talos ISO, rebuilds initramfs, then reboots.
EOF
}

TEST_VM_ID=""
TEMPLATE_VM_ID=""
BUILDER_VM_ID=""
REBOOT=0
while (($#)); do
  case "$1" in
    --test-vm-id) TEST_VM_ID=${2:?missing test VM ID}; shift 2 ;;
    --template-vm-id) TEMPLATE_VM_ID=${2:?missing template VM ID}; shift 2 ;;
    --builder-vm-id) BUILDER_VM_ID=${2:?missing builder VM ID}; shift 2 ;;
    --reboot) REBOOT=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ ${EUID} -eq 0 ]] || { echo "run as root on the Proxmox host" >&2; exit 2; }
[[ $TEST_VM_ID =~ ^[0-9]+$ && $TEMPLATE_VM_ID =~ ^[0-9]+$ ]] || {
  echo "VM IDs must be numeric" >&2; exit 2;
}
[[ $TEST_VM_ID != "$TEMPLATE_VM_ID" ]] || { echo "VM IDs must differ" >&2; exit 2; }
[[ -z "$BUILDER_VM_ID" || $BUILDER_VM_ID =~ ^[0-9]+$ ]] || { echo "builder VM ID must be numeric" >&2; exit 2; }
[[ ${VGPU_RESET_CONFIRMATION:-} == reset-proxmox-vgpu-to-baseline ]] || {
  echo "set VGPU_RESET_CONFIRMATION=reset-proxmox-vgpu-to-baseline" >&2; exit 2;
}
(( REBOOT )) || { echo "--reboot is required" >&2; exit 2; }

for command in qm mdevctl systemctl update-initramfs reboot; do
  command -v "$command" >/dev/null || { echo "required command is missing: $command" >&2; exit 2; }
done

# Stop first: one-slot mediated devices must be released before deletion.
for vm_id in "$TEST_VM_ID" "$TEMPLATE_VM_ID" ${BUILDER_VM_ID:+"$BUILDER_VM_ID"}; do
  if qm status "$vm_id" >/dev/null 2>&1; then
    qm stop "$vm_id" || true
    qm wait "$vm_id" || true
    qm destroy "$vm_id" --purge 1
  fi
done

# mdevctl is controller state; remove every persisted mediated-device definition.
while IFS= read -r uuid; do
  [[ -n "$uuid" ]] || continue
  mdevctl stop "$uuid" || true
  mdevctl undefine "$uuid" || true
done < <(find /sys/bus/mdev/devices -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null)

systemctl disable --now nvidia-vgpud nvidia-vgpu-mgr || true
# Remove only locally managed vGPU-unlock units and overrides.
while IFS= read -r unit_path; do
  unit=$(basename "$unit_path")
  systemctl disable --now "$unit" || true
  rm -f "$unit_path" "/etc/systemd/system/multi-user.target.wants/$unit"
done < <(find /etc/systemd/system -maxdepth 1 -name 'vgpu-unlock-*.service' -type f -print)
rm -rf /etc/systemd/system/nvidia-vgpud.service.d /etc/systemd/system/nvidia-vgpu-mgr.service.d
systemctl daemon-reload
if command -v nvidia-uninstall >/dev/null; then
  nvidia-uninstall --silent
fi
rm -f /var/lib/vz/template/iso/talos-vgpu.iso
update-initramfs -u -k all
reboot
