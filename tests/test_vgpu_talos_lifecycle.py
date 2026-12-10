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

    def test_failed_post_config_qemu_guest_agent_capture_serial_before_raising(self) -> None:
        module = lifecycle_module()
        evidence = Path("/protected/failed-installed-boot-serial.txt")
        with mock.patch.object(module, "talos_address", side_effect=subprocess.CalledProcessError(255, ["ssh"])), mock.patch.object(module.time, "sleep"), mock.patch.object(module, "capture_serial_boot") as capture:
            with self.assertRaisesRegex(RuntimeError, "did not return"):
                module.verify_talos_address("192.0.2.44", "192.0.2.43", "pve.example", "100", True, evidence)
        capture.assert_called_once_with("pve.example", "100", evidence, True)

    def test_failed_post_config_serial_capture_does_not_hide_guest_agent_failure(self) -> None:
        module = lifecycle_module()
        with mock.patch.object(module, "talos_address", side_effect=subprocess.CalledProcessError(255, ["ssh"])), mock.patch.object(module.time, "sleep"), mock.patch.object(module, "capture_serial_boot", side_effect=RuntimeError("capture unavailable")):
            with self.assertRaisesRegex(RuntimeError, "did not return") as failure:
                module.verify_talos_address("192.0.2.44", "192.0.2.43", "pve.example", "100", True, Path("/protected/serial.txt"))
        self.assertEqual(failure.exception.__notes__, ["serial capture failed"])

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

    def test_build_record_selects_distinct_immutable_bootstrap_before_gpu(self) -> None:
        module = lifecycle_module()
        final = "registry.example/installer@sha256:" + "a" * 64
        bootstrap = "registry.example/bootstrap@sha256:" + "b" * 64
        with tempfile.TemporaryDirectory() as directory:
            record = Path(directory) / "build.json"
            data = {"manifest": {"talos_version": "v1.14.1"}, "outputs": {"installer_image": final, "bootstrap_installer_image": bootstrap}}
            record.write_text(json.dumps(data))
            self.assertEqual(module.build_details(record), (bootstrap, "v1.14.1"))
            for value in (None, "registry.example/bootstrap:latest", final):
                with self.subTest(bootstrap=value):
                    invalid = json.loads(json.dumps(data))
                    if value is None:
                        invalid["outputs"].pop("bootstrap_installer_image")
                    else:
                        invalid["outputs"]["bootstrap_installer_image"] = value
                    record.write_text(json.dumps(invalid))
                    with self.assertRaisesRegex(ValueError, "bootstrap"):
                        module.build_details(record)

    def test_lifecycle_cli_accepts_new_or_existing_cluster_inputs(self) -> None:
        result = subprocess.run(["python3", SCRIPT, "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--secrets", result.stdout)
        self.assertIn("--join-machine-config", result.stdout)
        self.assertIn("--confirmation", result.stdout)
        self.assertIn("--registry-auth-file", result.stdout)

    def test_upgrade_rejects_empty_config_or_missing_agent_scope_before_probes(self) -> None:
        module = lifecycle_module()
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory)
            state, record, config = (private / name for name in ("state", "build", "talosconfig"))
            state.write_text("{}")
            record.write_text("{}")
            config.write_text("")
            config.chmod(0o600)
            base = [str(SCRIPT), "--tofu-state", str(state), "--run-directory", str(private / "run"), "--build-record", str(record), "--talosconfig", str(config), "--upgrade-installer", "bootstrap", "--apply", "--confirmation", module.CONFIRMATION]
            for empty in (True, False):
                with self.subTest(empty_config=empty):
                    config.write_text("" if empty else "protected-client")
                    argv = [*base, "--proxmox-ssh-target", "hv-fixture"] if empty else base
                    with mock.patch.object(module, "tofu_handoff") as probe, mock.patch.object(module, "run", side_effect=AssertionError("no target probes for invalid inputs")), mock.patch.object(module.sys, "argv", argv):
                        with self.assertRaises(ValueError):
                            module.main()
                        probe.assert_not_called()

    def test_upgrade_receipt_cannot_alias_preserved_client_config(self) -> None:
        module = lifecycle_module()
        for profile in ("bootstrap", "final"):
            for alias in ("symlink", "hardlink", "same-path"):
                with self.subTest(profile=profile, alias=alias), tempfile.TemporaryDirectory() as directory:
                    private = Path(directory)
                    run_directory = private / "run"
                    run_directory.mkdir()
                    receipt = run_directory / f"talos-upgrade-{profile}.json"
                    config = receipt if alias == "same-path" else private / "talosconfig"
                    config.write_text("protected-existing-client")
                    config.chmod(0o600)
                    if alias == "symlink":
                        receipt.symlink_to(config)
                    elif alias == "hardlink":
                        receipt.hardlink_to(config)
                    state, record = private / "state", private / "build"
                    state.write_text("{}")
                    record.write_text(json.dumps({"manifest": {"talos_version": "v1.14.1"}, "outputs": {"installer_image": "registry.example/final@sha256:" + "a" * 64, "bootstrap_installer_image": "registry.example/bootstrap@sha256:" + "b" * 64}}))
                    commands = []

                    def native(argv, apply, capture=False):
                        commands.append(argv)
                        return json.dumps({"result": [{"ip-addresses": [{"ip-address": "192.0.2.41"}]}]}) if argv[0] == "ssh" else "NVRM version: NVIDIA fixture"

                    argv = [str(SCRIPT), "--tofu-state", str(state), "--run-directory", str(run_directory), "--build-record", str(record), "--talosconfig", str(config), "--proxmox-ssh-target", "hv-fixture", "--upgrade-installer", profile, "--apply", "--confirmation", module.CONFIRMATION]
                    rejected = False
                    with mock.patch.object(module, "tofu_handoff", return_value={"vm_id": 703, "dhcp_address": "192.0.2.41"}), mock.patch.object(module, "run", side_effect=native), mock.patch.object(module.sys, "argv", argv):
                        try:
                            module.main()
                        except ValueError:
                            rejected = True
                    self.assertEqual(config.read_text(), "protected-existing-client")
                    self.assertFalse(any("upgrade" in command for command in commands))
                    self.assertTrue(rejected, "receipt alias must be rejected before upgrade")

    def test_cli_upgrade_preserves_cluster_state_and_requires_driver_before_final(self) -> None:
        module = lifecycle_module()
        for profile, driver_present, late_receipt_link in (
            ("bootstrap", False, False), ("final", True, False), ("final", False, False),
            ("bootstrap", False, True), ("final", True, True),
        ):
            with self.subTest(profile=profile, driver_present=driver_present, late_receipt_link=late_receipt_link), tempfile.TemporaryDirectory() as directory:
                private = Path(directory)
                state = private / "state.tfstate"
                state.write_text("{}")
                talosconfig = private / "talosconfig"
                talosconfig.write_text("protected-existing-client")
                talosconfig.chmod(0o600)
                run_directory = private / "run"
                run_directory.mkdir()
                receipt = run_directory / f"talos-upgrade-{profile}.json"
                secrets = run_directory / "secrets.yaml"
                secrets.write_text("existing-cluster-secrets")
                record = private / "build.json"
                bootstrap = "registry.example/bootstrap@sha256:" + "b" * 64
                final = "registry.example/installer@sha256:" + "a" * 64
                record.write_text(json.dumps({"manifest": {"talos_version": "v1.14.1"}, "outputs": {"installer_image": final, "bootstrap_installer_image": bootstrap}}))
                handoff = {"pve_node": "fixture", "vm_id": 703, "template_vm_id": 702, "mdev_uuid": "fixture", "parent_pci_device": "0000:01:00.0", "dhcp_address": "192.0.2.41"}
                commands = []

                def native(argv, apply, capture=False):
                    commands.append(argv)
                    if "upgrade" in argv and late_receipt_link:
                        receipt.symlink_to(talosconfig)
                    if argv[0] == "ssh":
                        self.assertEqual(argv[-2:], ["qm-guest-agent-network", "703"])
                        return json.dumps({"result": [{"ip-addresses": [{"ip-address": "192.0.2.41"}]}]})
                    if "read" in argv:
                        self.assertEqual(argv[-1], "/proc/driver/nvidia/version")
                        if not driver_present:
                            raise subprocess.CalledProcessError(1, argv)
                        return "NVRM version: NVIDIA vGPU driver"
                    return ""

                argv = [str(SCRIPT), "--tofu-state", str(state), "--run-directory", str(run_directory), "--build-record", str(record), "--talosconfig", str(talosconfig), "--proxmox-ssh-target", "hv-fixture", "--upgrade-installer", profile, "--apply", "--confirmation", module.CONFIRMATION]
                with mock.patch.object(module, "tofu_handoff", return_value=handoff), mock.patch.object(module, "run", side_effect=native), mock.patch.object(module.sys, "argv", argv):
                    if profile == "final" and not driver_present:
                        with self.assertRaises(subprocess.CalledProcessError):
                            module.main()
                    else:
                        self.assertEqual(module.main(), 0)
                upgrades = [command for command in commands if "upgrade" in command]
                if profile == "final" and not driver_present:
                    self.assertEqual(upgrades, [])
                else:
                    self.assertEqual(len(upgrades), 1)
                    self.assertEqual(upgrades[0][upgrades[0].index("--image") + 1], bootstrap if profile == "bootstrap" else final)
                    self.assertIn("--reboot-mode=powercycle", upgrades[0])
                    self.assertIn("--wait", upgrades[0])
                    self.assertIn("health", commands[-1])
                    self.assertIn("version", commands[-2])
                    if profile == "final":
                        self.assertLess(next(index for index, command in enumerate(commands) if "health" in command), commands.index(upgrades[0]))
                        self.assertLess(next(index for index, command in enumerate(commands) if "read" in command), commands.index(upgrades[0]))
                self.assertFalse(any(any(word in command for word in ("gen", "apply-config", "bootstrap", "reset", "kubeconfig")) for command in commands))
                self.assertEqual(secrets.read_text(), "existing-cluster-secrets")
                self.assertEqual(talosconfig.read_text(), "protected-existing-client")
                if profile == "bootstrap" or driver_present:
                    self.assertFalse(receipt.is_symlink())
                    self.assertEqual(stat.S_IMODE(receipt.stat().st_mode), 0o600)
                    self.assertEqual(json.loads(receipt.read_text()), {"profile": profile, "installer_image": bootstrap if profile == "bootstrap" else final, "authenticated_health_passed": True})

    def test_cli_installed_disk_verification_rejects_boot_fallback_before_health(self) -> None:
        module = lifecycle_module()
        disk = "scsi0: fixture:disk\n"
        cases = (
            ("disk-only", "boot: order=scsi0\n" + disk, True, True),
            ("iso-fallback", "boot: order=scsi0;ide2\n" + disk, True, False),
            ("network-fallback", "boot: order=scsi0;net0\n" + disk, True, False),
            ("missing-order", disk, True, False),
            ("duplicate-order", "boot: order=scsi0\nboot: order=scsi0\n" + disk, True, False),
            ("missing-disk", "boot: order=scsi0\n", True, False),
            ("duplicate-disk", "boot: order=scsi0\n" + disk + disk, True, False),
            ("empty-disk", "boot: order=scsi0\nscsi0: \n", True, False),
            ("none-disk", "boot: order=scsi0\nscsi0: none\n", True, False),
            ("cdrom-none", "boot: order=scsi0\nscsi0: none,media=cdrom\n", True, False),
            ("cdrom-iso", "boot: order=scsi0\nscsi0: fixture:installer.iso,media=cdrom\n", True, False),
            ("disk-media-option", "boot: order=scsi0\nscsi0: fixture:disk,media=disk,size=32G\n", True, True),
            ("missing-scope", "boot: order=scsi0\n" + disk, False, False),
            ("client-not-supplied", "boot: order=scsi0\n" + disk, True, False),
            ("client-missing", "boot: order=scsi0\n" + disk, True, False),
            ("client-directory", "boot: order=scsi0\n" + disk, True, False),
            ("client-symlink", "boot: order=scsi0\n" + disk, True, False),
            ("client-empty", "boot: order=scsi0\n" + disk, True, False),
            ("client-public", "boot: order=scsi0\n" + disk, True, False),
        )
        for name, config, scoped, accepted in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                private = Path(directory)
                state, record, client = (private / name for name in ("state", "build", "talosconfig"))
                for path, content in ((state, "{}"), (record, "{}"), (client, "preserved-client")):
                    path.write_text(content)
                    path.chmod(0o600)
                before = {path: path.read_bytes() for path in (state, record, client)}
                selected_client = client
                if name.startswith("client-"):
                    selected_client = private / "invalid-client"
                    if name == "client-not-supplied":
                        selected_client = None
                    elif name == "client-directory":
                        selected_client.mkdir(mode=0o700)
                    elif name == "client-symlink":
                        selected_client.symlink_to(client)
                    elif name in {"client-empty", "client-public"}:
                        selected_client.write_text("" if name == "client-empty" else "invalid-client")
                        selected_client.chmod(0o600 if name == "client-empty" else 0o644)
                run_directory = private / "run"
                run_directory.mkdir(mode=0o700)
                (run_directory / "sentinel").write_text("preserve")
                handoff = {"vgpu_test": {"value": {"pve_node": "fixture", "vm_id": 703, "template_vm_id": 702, "mdev_uuid": "fixture", "parent_pci_device": "0000:01:00.0", "ipv4_addresses": [["192.0.2.99"]]}}}
                commands = []

                def external(argv, **kwargs):
                    commands.append(argv)
                    if argv[0] == "tofu":
                        output = json.dumps(handoff)
                    elif "qm-guest-agent-network" in argv:
                        output = '[{"ip-addresses":[{"ip-address":"192.0.2.41"}]}]'
                    elif "qm-get-config" in argv:
                        output = config
                    else:
                        self.assertEqual(argv[0], "talosctl")
                        self.assertIn("health", argv)
                        output = ""
                    return subprocess.CompletedProcess(argv, 0, stdout=output)

                argv = [str(SCRIPT), "--tofu-state", str(state), "--run-directory", str(run_directory), "--build-record", str(record), "--verify-installed-disk-boot", "--apply"]
                if selected_client is not None:
                    argv += ["--talosconfig", str(selected_client)]
                if scoped:
                    argv += ["--proxmox-ssh-target", "hv-fixture"]
                failure = None
                with mock.patch.object(module.sys, "argv", argv), mock.patch.dict(module.os.environ, {}, clear=True), mock.patch.object(module.subprocess, "run", side_effect=external), contextlib.redirect_stdout(io.StringIO()):
                    try:
                        self.assertEqual(module.main(), 0)
                    except ValueError as error:
                        failure = str(error)
                health = [c for c in commands if c[0] == "talosctl"]
                if accepted:
                    self.assertIsNone(failure)
                    configs = [c for c in commands if "qm-get-config" in c]
                    self.assertEqual(len(configs), 1)
                    self.assertEqual(len(health), 1)
                    self.assertLess(commands.index(configs[0]), commands.index(health[0]))
                    self.assertIn("192.0.2.41", health[0])
                    self.assertNotIn("192.0.2.99", health[0])
                    self.assertIn("--wait-timeout=10m", health[0])
                else:
                    self.assertEqual(health, [], "ambiguous/fallback disk boot reached native health")
                    self.assertIsNotNone(failure)
                    if not scoped or name.startswith("client-"):
                        self.assertEqual(commands, [], "invalid client or missing scope reached a native probe")
                for path, content in before.items():
                    self.assertEqual(path.read_bytes(), content)
                self.assertEqual([p.name for p in run_directory.iterdir()], ["sentinel"])

    def test_cli_upgrade_preserves_digest_identity_for_native_image_store(self) -> None:
        module = lifecycle_module()
        for registry in ("registry.example", "registry.example:5443"):
            for tagged in (False, True):
                for profile in ("bootstrap", "final"):
                    with self.subTest(registry=registry, tagged=tagged, profile=profile), tempfile.TemporaryDirectory() as directory:
                        private = Path(directory)
                        state, record, config = (private / name for name in ("state", "build", "talosconfig"))
                        state.write_text("{}")
                        config.write_text("preserved-client")
                        config.chmod(0o600)
                        expected = {
                            "bootstrap": f"{registry}/team/bootstrap@sha256:" + "b" * 64,
                            "final": f"{registry}/team/installer@sha256:" + "a" * 64,
                        }
                        bootstrap = f"{registry}/team/bootstrap" + (":v1.14.1-bootstrap" if tagged else "") + "@sha256:" + "b" * 64
                        final = f"{registry}/team/installer" + (":v1.14.1" if tagged else "") + "@sha256:" + "a" * 64
                        record.write_text(json.dumps({"manifest": {"talos_version": "v1.14.1"}, "outputs": {"bootstrap_installer_image": bootstrap, "installer_image": final}}))
                        before = {path: path.read_bytes() for path in (state, record, config)}
                        handoff = {"vgpu_test": {"value": {"pve_node": "fixture", "vm_id": 703, "template_vm_id": 702, "mdev_uuid": "fixture", "parent_pci_device": "0000:01:00.0", "ipv4_addresses": []}}}
                        upgrades = []

                        def external(argv, **kwargs):
                            output = ""
                            if argv[0] == "tofu":
                                output = json.dumps(handoff)
                            elif argv[0] == "ssh":
                                output = '[{"ip-addresses":[{"ip-address":"192.0.2.41"}]}]'
                            elif "read" in argv:
                                output = "NVRM version: NVIDIA fixture"
                            elif "upgrade" in argv:
                                image = argv[argv.index("--image") + 1]
                                upgrades.append(image)
                                # Native Talos stores the canonical name after pulling tag+digest.
                                if image != expected[profile]:
                                    raise subprocess.CalledProcessError(1, argv, stderr="installer image not found in containerd store")
                            return subprocess.CompletedProcess(argv, 0, stdout=output)

                        run_directory = private / "run"
                        argv = [str(SCRIPT), "--tofu-state", str(state), "--run-directory", str(run_directory), "--build-record", str(record), "--talosconfig", str(config), "--proxmox-ssh-target", "hv-fixture", "--upgrade-installer", profile, "--apply", "--confirmation", module.CONFIRMATION]
                        with mock.patch.object(module.sys, "argv", argv), mock.patch.dict(module.os.environ, {}, clear=True), mock.patch.object(module.subprocess, "run", side_effect=external), contextlib.redirect_stdout(io.StringIO()):
                            self.assertEqual(module.main(), 0)
                        self.assertEqual(upgrades, [expected[profile]])
                        receipt = run_directory / f"talos-upgrade-{profile}.json"
                        self.assertEqual(json.loads(receipt.read_text()), {"profile": profile, "installer_image": expected[profile], "authenticated_health_passed": True})
                        self.assertEqual(stat.S_IMODE(receipt.stat().st_mode), 0o600)
                        for path, original in before.items():
                            self.assertEqual(path.read_bytes(), original)

    def test_cli_exports_a_regular_kubeconfig_at_the_recorded_path(self) -> None:
        module = lifecycle_module()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            run_directory = base / "run"
            record = base / "build.json"
            bootstrap = "registry.example:5443/bootstrap@sha256:" + "b" * 64
            tagged_bootstrap = "registry.example:5443/bootstrap:v1.14.1-bootstrap@sha256:" + "b" * 64
            record.write_text(json.dumps({"manifest": {"talos_version": "v1.14.1"}, "outputs": {"installer_image": "registry.example/installer@sha256:" + "a" * 64, "bootstrap_installer_image": tagged_bootstrap}}))
            original_record = record.read_bytes()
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
                    self.assertEqual(argv[argv.index("--install-image") + 1], bootstrap)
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
            self.assertEqual(record.read_bytes(), original_record)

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
