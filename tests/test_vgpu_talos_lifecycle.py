#!/usr/bin/env python3
"""Offline contract for the protected vGPU Talos lifecycle handoff."""

import importlib.util
import stat
import subprocess
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "talos/vgpu-extension/provision.py"


def lifecycle_module():
    spec = importlib.util.spec_from_file_location("vgpu_provision", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VgpuTalosLifecycleTests(unittest.TestCase):
    def test_opentofu_exports_the_non_secret_vm_handoff(self) -> None:
        outputs = (ROOT / "tofu/vgpu-test/outputs.tf").read_text()
        for field in ("pve_node", "vm_id", "template_vm_id", "mdev_uuid", "parent_pci_device", "ipv4_addresses"):
            self.assertIn(field, outputs)
        self.assertNotIn("proxmox_api_token", outputs)

    def test_wait_for_talos_api_times_out_cleanly(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module.socket, "create_connection", side_effect=OSError), mock.patch.object(module.time, "monotonic", side_effect=[0, 300]), mock.patch.object(module.time, "sleep"):
            with self.assertRaises(RuntimeError):
                module.wait_for_talos_api("192.0.2.44", timeout=300)

    def test_bootstrap_retries_transient_talos_api_restart(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "run", side_effect=[subprocess.CalledProcessError(1, ["talosctl"]), ""]), mock.patch.object(module.time, "sleep"):
            module.retry_bootstrap(["talosctl", "bootstrap"], True)

    def test_qemu_guest_agent_selection_requires_one_routable_ipv4_address(self) -> None:
        module = lifecycle_module()
        interfaces = '{"result":[{"ip-addresses":[{"ip-address":"127.0.0.1"},{"ip-address":"192.0.2.44"}]}]}'
        self.assertEqual(module.qemu_agent_address(interfaces), "192.0.2.44")
        self.assertEqual(module.qemu_agent_address('[{"ip-addresses":[{"ip-address":"192.0.2.45"}]}]'), "192.0.2.45")
        with self.assertRaises(ValueError):
            module.qemu_agent_address('{"result":[{"ip-addresses":[{"ip-address":"192.0.2.44"},{"ip-address":"192.0.2.45"}]}]}')

    def test_qemu_guest_agent_address_overrides_stale_tofu_handoff(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "discover_qemu_agent_address", return_value="192.0.2.45") as discover:
            self.assertEqual(module.talos_address("192.0.2.44", "pve.example", "100", True), "192.0.2.45")
        discover.assert_called_once_with("pve.example", "100", True)

    def test_failed_installed_api_captures_serial_before_raising(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "wait_for_talos_api", side_effect=RuntimeError("not ready")), mock.patch.object(module, "capture_serial_boot") as capture:
            with self.assertRaisesRegex(RuntimeError, "not ready"):
                module.wait_for_installed_api_with_serial("192.0.2.44", "pve.example", "100", Path("/protected/installed-serial.txt"), True)
        capture.assert_called_once_with("pve.example", "100", Path("/protected/installed-serial.txt"), True)

    def test_post_config_qemu_guest_agent_retry_absorbs_serial_reboot(self) -> None:
        module = lifecycle_module()
        transient = subprocess.CalledProcessError(255, ["ssh"])
        with mock.patch.object(module, "talos_address", side_effect=[transient, "192.0.2.44"]), mock.patch.object(module.time, "sleep"):
            self.assertEqual(module.verify_talos_address("192.0.2.44", "192.0.2.43", "pve.example", "100", True), "192.0.2.44")

    def test_post_config_qemu_guest_agent_address_must_match_selected_endpoint(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "talos_address", return_value="192.0.2.44"):
            self.assertEqual(module.verify_talos_address("192.0.2.44", "192.0.2.43", "pve.example", "100", True), "192.0.2.44")
        with mock.patch.object(module, "talos_address", return_value="192.0.2.45"):
            with self.assertRaisesRegex(RuntimeError, "changed"):
                module.verify_talos_address("192.0.2.44", "192.0.2.43", "pve.example", "100", True)

    def test_generated_config_names_the_scsi_install_disk(self) -> None:
        module = lifecycle_module()
        self.assertEqual(module.install_disk_args(), ["--install-disk", "/dev/sda"])

    def test_generated_config_keeps_the_unattended_installer_shape(self) -> None:
        source = SCRIPT.read_text()
        self.assertNotIn('"--config-patch",', source)

    def test_serial_capture_is_private_and_uses_guarded_helper(self) -> None:
        module = lifecycle_module()
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(module, "run", return_value="kernel evidence\n") as run:
            evidence = Path(directory) / "serial.txt"
            module.capture_serial_boot("pve.example", "100", evidence, True)
            self.assertEqual(evidence.read_text(), "kernel evidence\n")
            self.assertEqual(stat.S_IMODE(evidence.stat().st_mode), 0o600)
        run.assert_called_once_with(
            ["ssh", "pve.example", "sudo", "-n", module.SAFE_SUDO, "qm-capture-serial-boot", "100"],
            True,
            capture=True,
        )

    def test_serial_capture_completes_before_applying_machine_config(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "run") as run, mock.patch.object(module, "capture_serial_boot") as capture, mock.patch.object(module, "wait_for_talos_api") as wait:
            module.apply_config_after_serial_preflight(
                "pve.example", "100", "192.0.2.44", Path("/protected/controlplane.yaml"), Path("/protected/installer-serial.txt"), True
            )
        self.assertEqual(
            run.call_args_list,
            [
                mock.call(["ssh", "pve.example", "sudo", "-n", module.SAFE_SUDO, "qm-set-talos-disk-boot", "100"], True),
                mock.call(["ssh", "pve.example", "sudo", "-n", module.SAFE_SUDO, "qm-verify-talos-disk-boot", "100"], True),
                mock.call(["talosctl", "apply-config", "--insecure", "--nodes", "192.0.2.44", "--file", "/protected/controlplane.yaml"], True),
            ],
        )
        capture.assert_called_once_with("pve.example", "100", Path("/protected/installer-serial.txt"), True)
        wait.assert_called_once_with("192.0.2.44")

    def test_post_config_bootstrap_requires_the_generated_talosconfig_to_authenticate(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "retry_bootstrap") as retry:
            module.bootstrap_after_authentication(Path("/protected/talosconfig"), "192.0.2.44", True)
        self.assertEqual(
            retry.call_args_list,
            [
                mock.call(
                    [
                        "talosctl", "--talosconfig", "/protected/talosconfig", "--endpoints", "192.0.2.44",
                        "--nodes", "192.0.2.44", "version",
                    ],
                    True,
                ),
                mock.call(
                    [
                        "talosctl", "--talosconfig", "/protected/talosconfig", "--endpoints", "192.0.2.44",
                        "--nodes", "192.0.2.44", "bootstrap",
                    ],
                    True,
                ),
            ],
        )

    def test_build_record_requires_an_immutable_installer_and_talos_version(self) -> None:
        module = lifecycle_module()
        digest = "a" * 64
        with tempfile.NamedTemporaryFile("w") as record:
            record.write('{"manifest":{"talos_version":"v1.14.1"},"outputs":{"installer_image":"registry.example/installer@sha256:' + digest + '"}}')
            record.flush()
            self.assertEqual(
                module.build_details(Path(record.name)),
                (f"registry.example/installer@sha256:{digest}", "v1.14.1"),
            )

    def test_lifecycle_cli_accepts_new_or_existing_cluster_inputs(self) -> None:
        result = subprocess.run(["python3", SCRIPT, "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--secrets", result.stdout)
        self.assertIn("--join-machine-config", result.stdout)
        self.assertIn("--confirmation", result.stdout)

    def test_run_record_is_private_and_contains_only_handoff_values(self) -> None:
        module = lifecycle_module()
        with tempfile.TemporaryDirectory() as directory:
            record = Path(directory) / "vgpu-e2e.env"
            module.write_run_record(
                record,
                {
                    "PVE_NODE": "pve-test",
                    "VGPU_VM_ID": "9000",
                    "TALOS_TEMPLATE_VM_ID": "8000",
                    "VGPU_MDEV_UUID": "00000000-0000-0000-0000-000000000001",
                    "VGPU_PARENT_PCI_DEVICE": "0000:01:00.0",
                    "VGPU_BUILD_RECORD": "/protected/run/build.json",
                    "TALOSCONFIG": "/protected/run/talosconfig",
                    "KUBECONFIG": "/protected/run/kubeconfig",
                    "TALOS_ENDPOINT": "192.0.2.44",
                    "TALOS_NODE": "192.0.2.44",
                    "K8S_NODE": "vgpu-test",
                },
            )
            self.assertEqual(stat.S_IMODE(record.stat().st_mode), 0o600)
            content = record.read_text()
            self.assertIn('export TALOS_ENDPOINT="192.0.2.44"', content)
            self.assertNotIn("TOKEN", content)


if __name__ == "__main__":
    unittest.main()
