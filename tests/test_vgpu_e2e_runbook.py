#!/usr/bin/env python3
"""Offline contract for the interactive vGPU E2E runbook."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "vgpu-e2e-runbook.sh"


class VgpuE2ERunbookTests(unittest.TestCase):
    def test_script_has_the_required_guarded_stages(self) -> None:
        content = SCRIPT.read_text()
        self.assertIn("proxmox_vgpu_host_confirmation=apply-proxmox-vgpu-host", content)
        self.assertIn("proxmox_vgpu_unlock_confirmation=apply-proxmox-vgpu-unlock", content)
        self.assertNotIn("proxmox_vgpu_mdev_confirmation=apply-proxmox-vgpu-mdev", content)
        self.assertIn("Proxmox VM will own the selected mediated device", content)
        self.assertIn("mdev field expects the profile type", content)
        self.assertIn("apply-disposable-vgpu-test", content)
        self.assertIn("apply-disposable-vgpu-talos", content)
        self.assertIn("VGPU_E2E_FORCE_TALOS_PROVISION", content)
        self.assertIn('provision_args+=(--force)', content)
        self.assertIn("flux bootstrap git", content)
        self.assertIn("flux reconcile kustomization", content)
        self.assertIn("gpu-smoke", content)
        self.assertIn("nvidia-device-plugin", content)
        self.assertIn("Restore the disposable VM snapshot", content)
        self.assertIn("--collect-inputs", content)
        self.assertIn("write_new_private_file", content)
        self.assertIn("discover_dkms_version", content)
        self.assertIn("dkms status -m nvidia", content)
        self.assertIn("discover_mdev_inputs", content)
        self.assertIn("safe_sudo_capture mdevctl-list-parents", content)
        self.assertIn("safe_sudo_capture lspci-numeric \"$parent\"", content)
        self.assertIn("No NVIDIA mediated-device parent is exposed", content)
        self.assertIn("safe_sudo_capture mdevctl-types \"$DISCOVERED_MDEV_PARENT\"", content)
        self.assertNotIn("mdevctl types --parent '$DISCOVERED_MDEV_PARENT' | sed", content)
        self.assertNotIn("mapfile", content)
        self.assertIn("driver_branch_from_artifact", content)
        self.assertIn("generate_mdev_uuid", content)
        self.assertIn("discover_proxmox_version", content)
        self.assertIn("--ask-become-pass", content)
        self.assertIn("--apply-unlock", content)
        self.assertIn("VGPU_E2E_APPLY_UNLOCK", content)
        self.assertIn("VGPU_E2E_BECOME_PASSWORD_FILE", content)
        self.assertIn("--become-password-file", content)
        self.assertIn("Verify Ansible become access", content)
        self.assertGreaterEqual(content.count("ANSIBLE_INJECT_FACTS_AS_VARS=False"), 3)
        self.assertIn("flux bootstrap --help", content)
        self.assertIn('get kustomizations.kustomize.toolkit.fluxcd.io', content)
        self.assertIn("KUBERNETES_CHECKPOINT_REACHED", content)
        self.assertIn("journalctl -u nvidia-vgpud -u nvidia-vgpu-mgr -b --no-pager -n 100", content)
        self.assertIn("netbox.netbox.nb_inventory", content)
        self.assertIn("prepare_proxmox_endpoint", content)
        self.assertIn("proxmox-endpoint-from-netbox.tfvars", content)
        self.assertIn("- role: proxmox_node", content)
        self.assertIn("- platform: proxmox-ve", content)
        self.assertIn("- name: __no_vgpu_virtual_machines__", content)
        self.assertNotIn("curl --fail --silent", content)
        self.assertIn("select_proxmox_target", content)
        self.assertIn('return 1 # NetBox data may be stale; use the protected fallback.', content)
        self.assertIn("lspci -Dnn", content)
        self.assertIn("NetBox resolution failed (%s); using protected local inventory", content)
        self.assertIn('-var="vgpu_test_node_name=$PROXMOX_VGPU_NODE"', content)
        self.assertNotIn("sudo -n journalctl", content)
        self.assertIn("safe_sudo_remote qm-cold-reboot \"$VGPU_VM_ID\"", content)
        self.assertNotIn("qm stop '$VGPU_VM_ID'; qm wait '$VGPU_VM_ID'; qm start '$VGPU_VM_ID'", content)
        self.assertNotIn('run ssh "$PROXMOX_SSH_TARGET"', content)
        self.assertNotIn('capture ssh "$PROXMOX_SSH_TARGET"', content)
        self.assertIn('safe_sudo_remote qm-verify-talos-vm "$VGPU_TEST_VM_ID"', content)
        self.assertNotIn('safe_sudo_remote qm-verify-talos-disk-boot "$VGPU_VM_ID"', content)
        self.assertIn("safe_sudo_remote vgpu-host-ready", content)

    def test_runbook_uses_its_checkout_instead_of_a_stale_protected_repo_path(self) -> None:
        content = SCRIPT.read_text()
        self.assertIn("REPO=$SCRIPT_DIR", content)
        self.assertNotIn("REPO=${REPO:-$SCRIPT_DIR}", content)

    def test_empty_netbox_result_falls_back_to_the_approved_inventory(self) -> None:
        content = SCRIPT.read_text()
        self.assertNotIn('fail "NetBox returned no active Proxmox nodes."', content)
        self.assertIn("reason='no active NetBox Proxmox nodes'", content)
        self.assertIn('NetBox resolution failed (%s); using protected local inventory.', content)

    def test_target_selection_scopes_every_mutation_to_one_host(self) -> None:
        content = SCRIPT.read_text()
        self.assertIn("write_scoped_proxmox_inventory", content)
        self.assertIn('PROXMOX_VGPU_INVENTORY=$SCOPED_PROXMOX_VGPU_INVENTORY', content)
        self.assertIn('expected exactly one selected inventory host', content)
        self.assertIn('.proxmox_vgpu.hosts', content)
        self.assertIn('fallback inventory does not identify exactly one Proxmox host', content)

    def test_disposable_vm_id_is_allocated_after_template_creation(self) -> None:
        content = SCRIPT.read_text()
        self.assertIn('--next-vm-id-output "$VGPU_TEST_VM_ID_FILE"', content)
        self.assertIn('-var="vgpu_test_vm_id=$VGPU_TEST_VM_ID"', content)

    def test_empty_become_arguments_are_safe_with_nounset(self) -> None:
        content = SCRIPT.read_text()
        empty_expansion = '"${ANSIBLE_BECOME_ARGS[@]+"${ANSIBLE_BECOME_ARGS[@]}"}"'
        self.assertNotIn('"${ANSIBLE_BECOME_ARGS[@]-}"', content)
        self.assertGreaterEqual(content.count(empty_expansion), 6)

    def test_collect_inputs_generates_missing_host_vars_without_overwriting_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = self._input_environment(temp)
            host_vars = temp / "host.yml"
            manager = temp / "NVIDIA-vgpu-manager.run"
            manager.write_bytes(b"verified manager artifact")
            manager_sha256 = hashlib.sha256(manager.read_bytes()).hexdigest()
            result = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs"],
                cwd=ROOT,
                env=os.environ | {"VGPU_E2E_INTERACTIVE": "1"},
                input=f"{manager}\n",
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertEqual(host_vars.stat().st_mode & 0o777, 0o600)
            self.assertEqual(
                host_vars.read_text(),
                f"proxmox_vgpu_host_manager_path: '{manager}'\n"
                f"proxmox_vgpu_host_manager_sha256: '{manager_sha256}'\n",
            )

            original = host_vars.read_text()
            rerun = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs", "--non-interactive"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(rerun.returncode, 0, rerun.stderr + rerun.stdout)
            self.assertEqual(host_vars.read_text(), original)

    def test_collect_inputs_fails_noninteractively_when_a_required_file_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            env_file = self._input_environment(temp)
            result = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs", "--non-interactive"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("PROXMOX_VGPU_HOST_VARS is missing", result.stderr)
            self.assertFalse((temp / "host.yml").exists())

    def test_fake_cli_run_executes_stages_and_stops_after_successful_gpu_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            fake_bin = temp / "bin"
            fake_bin.mkdir()
            log = temp / "commands.log"
            state = temp / "state"
            state.mkdir()
            private_kubeconfig = temp / "private kubeconfig"
            private_kubeconfig.write_text("fixture client configuration\n")
            private_kubeconfig.chmod(0o600)
            for name in ("ansible-playbook", "tofu", "talosctl", "podman"):
                self._fake(fake_bin / name, '#!/usr/bin/env bash\nprintf "%s %s %s\\n" "$(basename "$0")" "${ANSIBLE_INJECT_FACTS_AS_VARS:-}" "$*" >> "$VGPU_FAKE_LOG"\nif [[ "$(basename "$0")" == tofu && "$*" == *console* ]]; then read -r query; [[ "$query" == *api_token* ]] && echo token || echo https://pve.example/api2/json; fi\nif [[ "$(basename "$0")" == ansible-playbook && "${VGPU_FAKE_FAIL_HOST:-0}" == 1 && "$*" == *proxmox_vgpu_host_apply=true* ]]; then exit 42; fi\n')
            self._fake(fake_bin / "curl", '#!/usr/bin/env bash\nprintf "curl %s\\n" "$*" >> "$VGPU_FAKE_LOG"\necho 200\n')
            self._fake(
                fake_bin / "ansible",
                '#!/usr/bin/env bash\nprintf "ansible %s\\n" "$*" >> "$VGPU_FAKE_LOG"\n'
                'if [[ "$*" == *"ansible.builtin.ping"* && "${VGPU_FAKE_FAIL_PING:-0}" == 1 ]]; then exit 42; fi\n'
                'if [[ "$*" == *"dkms status -m nvidia"* ]]; then echo "nvidia/570.148.06, 6.8.0-1-pve, x86_64: installed"; fi\n'
                'if [[ "$*" == *"lspci -Dnns"* ]]; then echo "0000:01:00.0 VGA compatible controller [0300]: NVIDIA Corporation [10de:1cb3]"; fi\n',
            )
            self._fake(
                fake_bin / "ssh",
                '#!/usr/bin/env bash\nprintf "ssh %s\\n" "$*" >> "$VGPU_FAKE_LOG"\n'
                'case "$*" in\n'
                '  *"dkms status -m nvidia"*) echo "nvidia/570.148.06, 6.8.0-1-pve, x86_64: installed" ;;\n'
                '  *"safe-sudo host-kernel-release"*) echo "7.0.14-19-pve" ;;\n'
                '  *"safe-sudo host-pve-version"*) echo "pve-manager/8.4.1/test" ;;\n'
                '  *"safe-sudo host-shortname"*) echo "stub-pve" ;;\n'
                '  *"safe-sudo mdevctl-list-parents"*) [[ "${VGPU_FAKE_NO_MDEV:-0}" == 1 ]] || echo "0000:01:00.0" ;;\n'
                '  *"safe-sudo mdevctl-types"*) if [[ -n "${VGPU_FAKE_PROFILES:-}" ]]; then IFS=, read -r -a profiles <<< "$VGPU_FAKE_PROFILES"; for profile in "${profiles[@]}"; do printf "  %s\\n    Name: Test %s\\n    Available instances: 1\\n" "$profile" "$profile"; done; elif [[ "${VGPU_FAKE_MULTI_MDEV:-0}" == 1 ]]; then printf "  nvidia-123\\n    Name: Test 1Q\\n    Available instances: 2\\n  nvidia-230\\n    Name: Test 2Q\\n    Available instances: 1\\n"; else echo "  nvidia-123"; fi ;;\n'
                '  *"safe-sudo lspci-numeric"*) echo "0000:01:00.0 VGA compatible controller: NVIDIA Corporation Test GPU [10de:1cb3]" ;;\n'
                'esac\n',
            )
            self._fake(
                fake_bin / "python3",
                "#!/usr/bin/env bash\nprintf 'python3 %s\\n' \"$*\" >> \"$VGPU_FAKE_LOG\"\n"
                "if [[ \"$1\" == - && \"${2:-}\" == \"$VGPU_RUN_DIRECTORY/vgpu-e2e.env\" ]]; then exec \"$VGPU_REAL_PYTHON\" \"$@\"; fi\n"
                "if [[ \"$*\" == *resolve_talos_iso.py* ]]; then mkdir -p \"$(dirname \"$TALOS_INSTALLER_ISO\")\"; : >\"$TALOS_INSTALLER_ISO\"; fi\n"
                "if [[ \"$*\" == *template.py* ]]; then mkdir -p \"$(dirname \"$TALOS_TEMPLATE_ID_FILE\")\"; echo 8000 >\"$TALOS_TEMPLATE_ID_FILE\"; echo 9000 >\"$VGPU_TEST_VM_ID_FILE\"; fi\n"
                "if [[ \"$*\" == *provision.py* && \"$*\" == *--apply* && \"$*\" != *--verify-maintenance-api* && \"$*\" != *--verify-installed-disk-boot* ]]; then\n"
                "  mkdir -p \"$VGPU_RUN_DIRECTORY\"\n"
                "  cat >\"$VGPU_RUN_DIRECTORY/vgpu-e2e.env\" <<'EOF'\n"
                "export PVE_NODE=stub-pve\nexport VGPU_VM_ID=9000\nexport TALOS_TEMPLATE_VM_ID=8000\n"
                "export VGPU_MDEV_UUID=00000000-0000-0000-0000-000000000001\n"
                "export VGPU_PARENT_PCI_DEVICE=0000:01:00.0\nexport TALOSCONFIG=/tmp/talosconfig\n"
                "export TALOS_ENDPOINT=192.0.2.44\n"
                "export TALOS_NODE=192.0.2.44\nexport K8S_NODE=stub-node\nEOF\n"
                "  printf 'export KUBECONFIG=%q\\n' \"${VGPU_FAKE_KUBECONFIG-}\" >>\"$VGPU_RUN_DIRECTORY/vgpu-e2e.env\"\n"
                "  printf '%s\\n' 'printf loaded >\"$VGPU_FAKE_STATE/record-sourced\"' >>\"$VGPU_RUN_DIRECTORY/vgpu-e2e.env\"\n"
                "fi\n",
            )
            self._fake(
                fake_bin / "flux",
                "#!/usr/bin/env bash\nprintf 'flux %s\\n' \"$*\" >> \"$VGPU_FAKE_LOG\"\n"
                "if [[ \"$1 $2 $3\" == 'get sources git' ]] && [[ ! -e \"$VGPU_FAKE_STATE/bootstrapped\" ]]; then exit 1; fi\n"
                "if [[ \"$1 $2\" == 'bootstrap git' ]]; then touch \"$VGPU_FAKE_STATE/bootstrapped\"; fi\n",
            )
            self._fake(
                fake_bin / "kubectl",
                "#!/usr/bin/env bash\nprintf 'kubectl %s\\n' \"$*\" >> \"$VGPU_FAKE_LOG\"\n"
                "if [[ \"$*\" == *'rollout status daemonset/nvidia-device-plugin'* && \"${VGPU_FAKE_FAIL_ROLLOUT:-0}\" == 1 ]]; then exit 42; fi\n"
                "case \"$*\" in\n"
                "  *'get nodes -l'*'-o name'*) echo node/stub-node ;;\n"
                "  *'get node stub-node'*'jsonpath'*) echo 1 ;;\n"
                "  *'get pods'*'--no-headers'*) printf 'plugin Running\\nsmoke Completed\\n' ;;\n"
                "  *'get pods'*) printf 'NAME READY STATUS\\nplugin 1/1 Running\\nsmoke 0/1 Completed\\n' ;;\n"
                "  *'logs job/gpu-smoke'*) echo 'Stub GPU, 570.0' ;;\n"
                "esac\n",
            )
            password_provider = temp / "become-password"
            self._fake(password_provider, "#!/usr/bin/env bash\nexit 0\n")
            env_file = temp / "runbook.env"
            for name in ("inventory.ini", "mdev.yml", "compat.yml", "build.json", "vgpu.tfvars", "plex.claim"):
                (temp / name).write_text("stub\n")
            (temp / "inventory.ini").write_text("stub-pve ansible_host=stub-pve\n")
            (temp / "mdev.yml").write_text("proxmox_vgpu_mdev_type: 'nvidia-230'\n")
            relative_inventory = os.path.relpath(temp / "inventory.ini", ROOT)
            (temp / "host.yml").write_text(
                "proxmox_vgpu_host_manager_path: '/protected/NVIDIA-Linux-x86_64-580.65.05-vgpu-kvm.run'\n"
            )
            env_file.write_text(
                f"export REPO={ROOT}\n"
                f"export VGPU_PRIVATE_DIR={state}\n"
                f"export TF_DATA_DIR={state / 'tfdata'}\n"
                f"export VGPU_TOFU_STATE={state / 'test.tfstate'}\n"
                f"export VGPU_TOFU_PLAN={state / 'test.plan'}\n"
                f"export VGPU_RUN_DIRECTORY={state / 'run'}\n"
                f"export VGPU_COMPAT_MANIFEST={temp / 'compat.yml'}\n"
                f"export VGPU_BUILD_RECORD={temp / 'build.json'}\n"
                f"export PROXMOX_VGPU_INVENTORY={relative_inventory}\n"
                f"export PROXMOX_VGPU_HOST_VARS={temp / 'host.yml'}\n"
                f"export PROXMOX_VGPU_UNLOCK_VARS={temp / 'unlock.yml'}\n"
                f"export PROXMOX_VGPU_MDEV_VARS={temp / 'mdev.yml'}\n"
                f"export VGPU_TFVARS={temp / 'vgpu.tfvars'}\n"
                f"export TALOS_INSTALLER_ISO={state / 'talos' / 'installer.iso'}\n"
                f"export TALOS_TEMPLATE_ID_FILE={state / 'talos' / 'template-vm-id'}\n"
                "export TALOS_TEMPLATE_STORAGE=local-lvm\n"
                "export METALLB_POOL_CIDR=192.0.2.0/24\n"
                f"export PLEX_CLAIM_FILE={temp / 'plex.claim'}\n"
                "export PROXMOX_SSH_TARGET=stub-pve\n"
                "export PROXMOX_VGPU_NODE=stub-pve\n"
                "export FLUX_GIT_URL=ssh://example.invalid/repo.git\n"
                "export FLUX_GIT_PRIVATE_KEY_FILE=/tmp/key\n"
                f"export VGPU_E2E_BECOME_PASSWORD_FILE={password_provider}\n"
            )
            env = os.environ | {
                "PATH": f"{fake_bin}:{os.environ['PATH']}",
                "VGPU_FAKE_LOG": str(log),
                "VGPU_FAKE_STATE": str(state),
                "VGPU_FAKE_KUBECONFIG": str(private_kubeconfig),
                "VGPU_REAL_PYTHON": sys.executable,
                "VGPU_E2E_NONINTERACTIVE": "1",
                "VGPU_E2E_AUTO_APPROVE": "1",
                "VGPU_E2E_ASK_BECOME_PASS": "0",
            }
            result = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("WARNING: Unvalidated Proxmox vGPU Manager/kernel pair", result.stderr)
            commands = log.read_text()
            self.assertIn("safe-sudo host-kernel-release", commands)
            self.assertIn("flux bootstrap git", commands)
            self.assertIn("--upgrade-installer final", commands)
            plans = [line for line in commands.splitlines() if line.startswith("tofu ") and " plan " in line]
            self.assertEqual(len(plans), 3, "create, disk-only, and mdev plans must be distinct")
            for plan, mdev, installed_disk in zip(plans, ("false", "false", "true"), ("false", "true", "true")):
                self.assertIn(f"-var=vgpu_mdev_attach={mdev}", plan)
                self.assertIn(f"-var=vgpu_installed_disk_boot={installed_disk}", plan)
            install = [line for line in commands.splitlines() if "provision.py" in line and "--apply" in line and "--verify-" not in line and "--upgrade-installer" not in line]
            self.assertEqual(len(install), 1)
            self.assertLess(commands.index(install[0]), commands.index(plans[1]))
            self.assertLess(commands.index(plans[1]), commands.index("safe-sudo qm-cold-reboot"))
            self.assertLess(commands.index("safe-sudo qm-cold-reboot"), commands.index("--verify-installed-disk-boot"))
            self.assertLess(commands.index("--verify-installed-disk-boot"), commands.index(plans[2]))
            self.assertNotIn("safe-sudo qm-verify-talos-disk-boot", commands)
            self.assertLess(commands.index("--verify-installed-disk-boot"), commands.index("--upgrade-installer final"))
            self.assertLess(commands.index("/proc/driver/nvidia/version"), commands.index("--upgrade-installer final"))
            self.assertLess(commands.index("--upgrade-installer final"), commands.index("flux bootstrap git"))
            self.assertIn("flux reconcile kustomization vgpu-test", commands)
            self.assertIn("flux reconcile kustomization metallb-config", commands)
            self.assertIn("flux reconcile kustomization plex", commands)
            self.assertIn("template.py", commands)
            self.assertIn("verify_metallb_allocation.py", commands)
            self.assertIn("plex_claim.py", commands)
            self.assertIn("kubectl -n vgpu-test logs job/gpu-smoke", commands)
            self.assertIn("tofu", commands)
            self.assertIn("-var=vgpu_test_node_name=stub-pve", commands)
            self.assertIn("--become-password-file", commands)
            self.assertIn("ansible.builtin.command -a true", commands)
            self.assertIn("ansible.builtin.ping", commands)
            self.assertIn(f"-i {(state / 'inventory' / 'proxmox-vgpu-selected.ini').resolve()}", commands)
            self.assertNotIn(f"-i {temp.resolve() / 'inventory.ini'}", commands)
            self.assertNotIn("--ask-become-pass", commands)
            self.assertEqual(commands.count("ansible-playbook False"), 1)
            self.assertNotIn("proxmox_vgpu_unlock_apply=true", commands)
            self.assertFalse((temp / "unlock.yml").exists())
            self.assertIn("safe-sudo mdevctl-list-parents", commands)
            self.assertIn("safe-sudo mdevctl-types", commands)

            empty_kubeconfig = temp / "empty-kubeconfig"
            empty_kubeconfig.touch()
            empty_kubeconfig.chmod(0o600)
            public_kubeconfig = temp / "public-kubeconfig"
            public_kubeconfig.write_text("fixture client\n")
            public_kubeconfig.chmod(0o644)
            linked_kubeconfig = temp / "linked-kubeconfig"
            linked_kubeconfig.symlink_to(private_kubeconfig)
            separated_kubeconfig = temp / f"client{os.pathsep}alternate"
            separated_kubeconfig.write_text("fixture client\n")
            separated_kubeconfig.chmod(0o600)
            invalid_kubeconfigs = {
                "empty-value": "", "relative": "relative-kubeconfig",
                "missing": str(temp / "missing-kubeconfig"), "directory": str(temp),
                "empty-file": str(empty_kubeconfig), "public": str(public_kubeconfig),
                "symlink": str(linked_kubeconfig),
                "path-list": f"{private_kubeconfig}:{private_kubeconfig}",
                "existing-path-separator-filename": str(separated_kubeconfig),
            }
            for label, invalid in invalid_kubeconfigs.items():
                with self.subTest(kubeconfig=label):
                    log.write_text("")
                    sourced = state / "record-sourced"
                    sourced.unlink(missing_ok=True)
                    rejected = subprocess.run(
                        ["bash", SCRIPT, "--env", str(env_file)], cwd=ROOT,
                        env=env | {"VGPU_FAKE_KUBECONFIG": invalid, "KUBECONFIG": str(private_kubeconfig)},
                        capture_output=True, text=True,
                    )
                    self.assertFalse(sourced.exists(), "invalid KUBECONFIG record must not be sourced/exported")
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertIn("KUBECONFIG", rejected.stderr)
                    self.assertNotIn("kubectl ", log.read_text())

            no_provider_env = temp / "runbook-no-provider.env"
            no_provider_env.write_text(
                env_file.read_text().replace(f"export VGPU_E2E_BECOME_PASSWORD_FILE={password_provider}\n", "")
            )
            log.write_text("")
            no_provider_run = subprocess.run(
                ["bash", SCRIPT, "--env", str(no_provider_env)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_MULTI_MDEV": "1"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(no_provider_run.returncode, 0, no_provider_run.stderr + no_provider_run.stdout)
            self.assertIn("Discovered vGPU profile: nvidia-230", no_provider_run.stdout)
            self.assertNotIn("--become-password-file", log.read_text())

            log.write_text("")
            (temp / "mdev.yml").write_text("stub\n")
            numbered_selection = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_MULTI_MDEV": "1", "VGPU_E2E_NONINTERACTIVE": "0", "VGPU_E2E_INTERACTIVE": "1"},
                input="2\n",
                capture_output=True,
                text=True,
            )
            self.assertEqual(numbered_selection.returncode, 0, numbered_selection.stderr + numbered_selection.stdout)
            self.assertIn("[1] nvidia-123", numbered_selection.stderr)
            self.assertIn("[2] nvidia-230", numbered_selection.stderr)
            self.assertIn("Available instances: 1", numbered_selection.stdout)
            self.assertIn("Discovered vGPU profile: nvidia-230", numbered_selection.stdout)

            profiles = (
                "nvidia-222", "nvidia-223", "nvidia-224", "nvidia-225", "nvidia-226",
                "nvidia-227", "nvidia-228", "nvidia-229", "nvidia-230", "nvidia-231",
                "nvidia-232", "nvidia-233", "nvidia-234", "nvidia-252",
            )
            (temp / "mdev.yml").unlink()
            all_profiles = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_PROFILES": ",".join(profiles), "VGPU_E2E_NONINTERACTIVE": "0", "VGPU_E2E_INTERACTIVE": "1"},
                input="14\n",
                capture_output=True,
                text=True,
            )
            self.assertEqual(all_profiles.returncode, 0, all_profiles.stderr + all_profiles.stdout)
            for index, profile in enumerate(profiles, start=1):
                self.assertIn(f"[{index}] {profile}", all_profiles.stderr)
            self.assertIn("Discovered vGPU profile: nvidia-252", all_profiles.stdout)
            self.assertIn("proxmox_vgpu_mdev_type: 'nvidia-252'", (temp / "mdev.yml").read_text())

            no_provider_env = temp / "runbook-no-provider.env"
            no_provider_env.write_text(env_file.read_text().replace(f"export VGPU_E2E_BECOME_PASSWORD_FILE={password_provider}\n", ""))
            log.write_text("")
            no_provider = subprocess.run(
                ["bash", SCRIPT, "--env", str(no_provider_env)],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(no_provider.returncode, 0, no_provider.stderr + no_provider.stdout)
            self.assertNotIn("ansible.builtin.command -a true", log.read_text())

            log.write_text("")
            preflight_failed = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_FAIL_PING": "1"},
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(preflight_failed.returncode, 0)
            self.assertIn("ssh-agent", preflight_failed.stderr)
            self.assertNotIn("ansible-playbook", log.read_text())

            log.write_text("")
            declined_unlock = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file), "--apply-unlock"],
                cwd=ROOT,
                env=env | {"VGPU_E2E_AUTO_APPROVE": "0", "VGPU_E2E_NONINTERACTIVE": "0", "VGPU_E2E_INTERACTIVE": "1"},
                input="y\nn\ny\ny\ny\ny\ny\ny\ny\ny\ny\n",
                capture_output=True,
                text=True,
            )
            self.assertEqual(declined_unlock.returncode, 0, declined_unlock.stderr + declined_unlock.stdout)
            self.assertIn("Skipped optional self-supported DualCoder vGPU unlock.", declined_unlock.stdout)
            self.assertNotIn("proxmox_vgpu_unlock_apply=true", log.read_text())

            log.write_text("")
            applied_unlock = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file), "--apply-unlock"],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(applied_unlock.returncode, 0, applied_unlock.stderr + applied_unlock.stdout)
            applied_commands = log.read_text()
            self.assertIn("proxmox_vgpu_unlock_apply=true", applied_commands)
            self.assertEqual(
                (temp / "unlock.yml").read_text(),
                "proxmox_vgpu_unlock_dkms_version: '570.148.06'\n",
            )

            log.write_text("")
            failed = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_FAIL_ROLLOUT": "1"},
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(failed.returncode, 0)
            failed_commands = log.read_text()
            self.assertIn("kubectl -n flux-system get kustomizations.kustomize.toolkit.fluxcd.io", failed_commands)
            self.assertIn("journalctl -u nvidia-vgpud -u nvidia-vgpu-mgr -b --no-pager -n 100", failed_commands)
            self.assertIn("--become-password-file", failed_commands)
            self.assertNotIn("--ask-become-pass", failed_commands)
            self.assertNotIn("kubectl -n vgpu-test logs job/gpu-smoke", failed_commands)

            log.write_text("")
            host_failed = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_FAIL_HOST": "1"},
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(host_failed.returncode, 0)
            self.assertNotIn("kubectl -n flux-system get kustomizations.kustomize.toolkit.fluxcd.io", log.read_text())

            no_mdev = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file)],
                cwd=ROOT,
                env=env | {"VGPU_FAKE_NO_MDEV": "1"},
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(no_mdev.returncode, 0)
            self.assertIn("No NVIDIA mediated-device parent is exposed", no_mdev.stderr)

    @staticmethod
    def _input_environment(temp: Path) -> Path:
        for name in ("inventory.ini", "unlock.yml", "mdev.yml", "compat.yml", "vgpu.tfvars"):
            (temp / name).write_text("existing\n")
        (temp / "inventory.ini").write_text("stub-pve ansible_host=stub-pve\n")
        env_file = temp / "runbook.env"
        env_file.write_text(
            f"export REPO={ROOT}\n"
            f"export VGPU_PRIVATE_DIR={temp / 'state'}\n"
            f"export VGPU_COMPAT_MANIFEST={temp / 'compat.yml'}\n"
            f"export PROXMOX_VGPU_INVENTORY={temp / 'inventory.ini'}\n"
            f"export PROXMOX_VGPU_HOST_VARS={temp / 'host.yml'}\n"
            f"export PROXMOX_VGPU_UNLOCK_VARS={temp / 'unlock.yml'}\n"
            f"export PROXMOX_VGPU_MDEV_VARS={temp / 'mdev.yml'}\n"
            f"export VGPU_TFVARS={temp / 'vgpu.tfvars'}\n"
            "export PROXMOX_SSH_TARGET=stub-pve\n"
            "export PROXMOX_VGPU_NODE=stub-pve\n"
        )
        return env_file

    @staticmethod
    def _fake(path: Path, body: str) -> None:
        path.write_text(body)
        path.chmod(0o755)


if __name__ == "__main__":
    unittest.main()
