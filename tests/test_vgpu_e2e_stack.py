#!/usr/bin/env python3
"""Offline contract for the opt-in vGPU end-to-end test stack."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_opentofu_vm_is_explicitly_gated_and_uses_an_mdev() -> None:
    vm = read("tofu/vgpu-test/main.tf")
    checks = read("tofu/vgpu-test/checks.tf")
    assert 'resource "proxmox_virtual_environment_vm" "vgpu_test"' in vm
    assert "hostpci" in vm
    assert "mdev" in vm and "var.vgpu_mdev_uuid" in vm
    assert "var.vgpu_test_apply" in vm
    assert "enabled = var.vgpu_qemu_agent_enabled" in vm
    agent = read("tofu/vgpu-test/variables.tf").split('variable "vgpu_qemu_agent_enabled" {', 1)[1].split("}", 1)[0]
    assert "default     = true" in agent
    assert 'var.vgpu_installed_disk_boot ? ["scsi0"] : null' in vm
    installed_boot = read("tofu/vgpu-test/variables.tf").split('variable "vgpu_installed_disk_boot" {', 1)[1].split("}", 1)[0]
    assert "type        = bool" in installed_boot
    assert "default     = false" in installed_boot
    assert "vgpu_test_confirmation" in checks
    assert "ipv4_addresses" in read("tofu/vgpu-test/outputs.tf")


def test_flux_gpu_smoke_stack_is_isolated_from_default_infrastructure() -> None:
    infra = read("kubernetes/clusters/talos/infrastructure.yaml")
    test_kustomization = read("kubernetes/clusters/talos/tests/vgpu/kustomization.yaml")
    smoke = read("kubernetes/clusters/talos/tests/vgpu/gpu-smoke.yaml")
    assert "tests/vgpu" not in infra
    assert "nvidia-device-plugin.yaml" in test_kustomization
    assert "nvidia.com/gpu" in smoke
    assert "vgpu.example.invalid/test" in smoke
    assert "calan" not in smoke


def test_talos_extension_recipe_is_manifest_driven() -> None:
    recipe = read("talos/vgpu-extension/README.md")
    assert "validate_vgpu_compatibility_manifest.py" in recipe
    assert "guest_driver_artifact_sha256" in recipe
    assert "nvenc_patch_enabled" in recipe
    assert "SSH" not in recipe
    assert "provision.py" in recipe
    assert "qemu-guest-agent" in recipe


def test_e2e_environment_example_separates_inputs_from_derived_values() -> None:
    example = ROOT / "vgpu-e2e.example.env"
    content = example.read_text()
    assert "Operator-supplied inputs" in content
    assert "Generated or discovered values" in content
    for variable in (
        "PROXMOX_VGPU_INVENTORY",
        "VGPU_COMPAT_MANIFEST",
        "VGPU_TFVARS",
        "VGPU_MDEV_UUID",
        "TALOS_INSTALLER_ISO",
        "TALOS_TEMPLATE_ID_FILE",
        "TALOS_TEMPLATE_STORAGE",
        "KUBECONFIG",
        "TALOSCONFIG",
        "TALOS_ENDPOINT",
        "TALOS_NODE",
        "K8S_NODE",
    ):
        assert variable in content
    result = subprocess.run(["bash", "-n", example], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


if __name__ == "__main__":
    test_opentofu_vm_is_explicitly_gated_and_uses_an_mdev()
    test_flux_gpu_smoke_stack_is_isolated_from_default_infrastructure()
    test_talos_extension_recipe_is_manifest_driven()
    test_e2e_environment_example_separates_inputs_from_derived_values()
    print("vGPU end-to-end stack contract checks passed")
