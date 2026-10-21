#!/usr/bin/env python3
"""Offline contract for the guarded Proxmox vGPU baseline reset."""

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class VgpuBaselineResetTests(unittest.TestCase):
    def test_reset_script_is_explicit_and_fail_closed(self) -> None:
        script = (ROOT / "scripts" / "reset_proxmox_vgpu_baseline.sh").read_text()

        for required in (
            "VGPU_RESET_CONFIRMATION=reset-proxmox-vgpu-to-baseline",
            "--builder-vm-id",
            "--reboot",
            "nvidia-uninstall",
            "qm destroy",
            'for vm_id in "$TEST_VM_ID" "$TEMPLATE_VM_ID" ${BUILDER_VM_ID:+"$BUILDER_VM_ID"}',
            "mdevctl stop",
            "mdevctl undefine",
            "systemctl disable --now nvidia-vgpud nvidia-vgpu-mgr",
            "vgpu-unlock-*.service",
            "systemctl daemon-reload",
            "rm -f /var/lib/vz/template/iso/talos-vgpu.iso",
        ):
            self.assertIn(required, script)

        self.assertIn('if command -v nvidia-uninstall >/dev/null; then', script)
        self.assertNotIn('for command in qm mdevctl systemctl nvidia-uninstall update-initramfs reboot', script)
        self.assertNotIn("sudo", script)


if __name__ == "__main__":
    unittest.main()
