#!/usr/bin/env python3
"""Offline contract for the protected vGPU Talos lifecycle handoff."""

import importlib.util
import contextlib
import io
import json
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

    def test_registry_auth_preserves_unattended_config_and_stays_private(self) -> None:
        module = lifecycle_module()
        original = "version: v1alpha1\n---\napiVersion: v1alpha1\nkind: UnattendedInstallConfig\nprovisioning:\n    diskSelector:\n        match: disk.dev_path == \"/dev/sda\"\n"
        auth = {"apiVersion": "v1alpha1", "kind": "RegistryAuthConfig", "name": "registry.example", "username": "reader", "password": "fixture-only-secret"}
        with tempfile.TemporaryDirectory() as directory:
            machine = Path(directory) / "controlplane.yaml"
            source = Path(directory) / "registry.json"
            machine.write_text(original)
            source.write_text(json.dumps(auth))
            source.chmod(0o600)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                module.append_registry_auth(machine, source, "registry.example/installer@sha256:" + "a" * 64, True)
            self.assertTrue(machine.read_text().startswith(original))
            self.assertEqual(json.loads(machine.read_text().rsplit("\n---\n", 1)[1]), auth)
            self.assertEqual(stat.S_IMODE(machine.stat().st_mode), 0o600)
            self.assertEqual(json.loads(source.read_text()), auth)
            self.assertNotIn(auth["password"], output.getvalue())

    def test_registry_auth_dry_run_and_invalid_inputs_do_not_mutate_config(self) -> None:
        module = lifecycle_module()
        valid = {"apiVersion": "v1alpha1", "kind": "RegistryAuthConfig", "name": "registry.example", "username": "reader", "password": "fixture-only-secret"}
        installer = "registry.example/installer@sha256:" + "a" * 64
        with tempfile.TemporaryDirectory() as directory:
            machine, source = Path(directory) / "controlplane.yaml", Path(directory) / "registry.json"
            machine.write_text("original\n")
            source.write_text(json.dumps(valid))
            source.chmod(0o600)
            module.append_registry_auth(machine, source, installer, False)
            self.assertEqual(machine.read_text(), "original\n")
            for change in ({"name": "other.example"}, {"password": ""}, {"password": "bad\x1bvalue"}, {"unexpected": "field"}):
                with self.subTest(change=list(change)):
                    source.write_text(json.dumps({**valid, **change}))
                    with self.assertRaises(ValueError) as error:
                        module.append_registry_auth(machine, source, installer, True)
                    self.assertNotIn(valid["password"], str(error.exception))
                    self.assertEqual(machine.read_text(), "original\n")
            source.write_text(json.dumps(valid))
            source.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "private regular file"):
                module.append_registry_auth(machine, source, installer, True)
            self.assertEqual(machine.read_text(), "original\n")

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
        self.assertIn("--registry-auth-file", result.stdout)

    def test_cli_exports_a_regular_kubeconfig_at_the_recorded_path(self) -> None:
        module = lifecycle_module()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            run_directory = base / "run"
            record = base / "build.json"
            record.write_text(json.dumps({"manifest": {"talos_version": "v1.14.1"}, "outputs": {"installer_image": "registry.example/installer@sha256:" + "a" * 64}}))
            secrets = base / "secrets.yaml"
            secrets.write_text("fixture secrets\n")
            handoff = {"vgpu_test": {"value": {"pve_node": "pve-test", "vm_id": 9000, "template_vm_id": 8000, "mdev_uuid": "fixture-profile", "parent_pci_device": "0000:01:00.0", "ipv4_addresses": []}}}

            def external(argv, **kwargs):
                output = ""
                if argv[0] == "tofu":
                    output = json.dumps(handoff)
                elif "qm-guest-agent-network" in argv:
                    output = '[{"ip-addresses":[{"ip-address":"192.0.2.44"}]}]'
                elif argv[:3] == ["talosctl", "gen", "config"]:
                    target = Path(argv[argv.index("--output") + 1])
                    (target / "controlplane.yaml").write_text("fixture config\n")
                    (target / "talosconfig").write_text("fixture client\n")
                elif argv[0] == "talosctl" and "kubeconfig" in argv:
                    # Native Talos accepts a directory and writes its kubeconfig file there.
                    target = Path(argv[argv.index("kubeconfig") + 1])
                    target.mkdir(parents=True, exist_ok=True)
                    (target / "kubeconfig").write_text("fixture kubeconfig\n")
                elif argv[0] == "kubectl":
                    if not Path(argv[argv.index("--kubeconfig") + 1]).is_file():
                        raise subprocess.CalledProcessError(1, argv, stderr="kubeconfig is not a regular file")
                    output = json.dumps({"items": [{"metadata": {"name": "node-test"}, "status": {"addresses": [{"address": "192.0.2.44"}]}}]})
                return subprocess.CompletedProcess(argv, 0, stdout=output)

            argv = [str(SCRIPT), "--tofu-state", str(base / "state"), "--run-directory", str(run_directory), "--build-record", str(record), "--secrets", str(secrets), "--proxmox-ssh-target", "pve-test", "--apply", "--confirmation", module.CONFIRMATION]
            with mock.patch.object(module.sys, "argv", argv), mock.patch.dict(module.os.environ, {}, clear=True), mock.patch.object(module.subprocess, "run", side_effect=external), mock.patch.object(module.socket, "create_connection"), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(module.main(), 0)
            self.assertTrue((run_directory / "kubeconfig").is_file())
            self.assertIn(f'export KUBECONFIG="{run_directory}/kubeconfig"', (run_directory / "vgpu-e2e.env").read_text())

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
