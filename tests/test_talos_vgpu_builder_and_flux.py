#!/usr/bin/env python3
"""Offline contract for the protected Talos vGPU builder and Flux fixture gate."""

from pathlib import Path
import importlib.util
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_builder_requires_pinned_forks_and_records_immutable_outputs() -> None:
    builder = read("talos/vgpu-extension/build.py")
    guide = read("talos/vgpu-extension/README.md")
    for field in (
        "talos_source_url",
        "talos_source_revision",
        "extensions_source_url",
        "extensions_source_revision",
        "builder_workspace",
        "build_result_path",
        "extension_output_path",
    ):
        assert field in builder
    assert "vgpu-kernel" in builder
    assert "vgpu-extension" in builder
    assert "vgpu-imager" in builder
    assert "NVENC_PATCH_SHA256" in builder
    assert "@sha256:" in builder
    assert "protected forks" in guide


def load_builder():
    spec = importlib.util.spec_from_file_location("vgpu_builder", ROOT / "talos/vgpu-extension/build.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_builder_prefers_gnu_make_on_macos() -> None:
    builder = load_builder()
    platform, which = builder.sys.platform, builder.shutil.which
    try:
        builder.sys.platform = "darwin"
        builder.shutil.which = lambda command: "/opt/homebrew/bin/gmake" if command == "gmake" else None
        assert builder.select_make() == "gmake"
    finally:
        builder.sys.platform, builder.shutil.which = platform, which


def test_builder_verifies_driver_sha256_without_file_digest() -> None:
    builder = load_builder()
    file_digest = getattr(builder.hashlib, "file_digest", None)
    try:
        if file_digest:
            delattr(builder.hashlib, "file_digest")
        with tempfile.NamedTemporaryFile("wb") as artifact:
            artifact.write(b"grid-driver")
            artifact.flush()
            builder.verify_sha256(Path(artifact.name), "736a34ba86ac3b92cc9b193065302a5c68023764feb189c04f17e8a7f69bc5b2")
    finally:
        if file_digest:
            builder.hashlib.file_digest = file_digest


def test_builder_reuses_validated_immutable_grid_extension() -> None:
    builder = load_builder()
    image = "ghcr.io/calan/grid-kmod-nvidia:v1@sha256:" + "4" * 64
    calls = []
    original_run = builder.run
    try:
        builder.run = lambda argv, dry_run=False: calls.append((argv, dry_run))
        with tempfile.TemporaryDirectory() as directory:
            result = Path(directory) / "result.json"
            result.write_text(json.dumps({"kernel_image": "registry.example.invalid/calan/kernel:v1@sha256:" + "1" * 64}))
            builder.reuse_grid_extension(result, image)
            assert json.loads(result.read_text())["extension_image"] == image
    finally:
        builder.run = original_run
    assert calls == [(["crane", "manifest", image], False)]


def build_result(extension_image: str = "registry.example.invalid/calan/grid:v1@sha256:" + "2" * 64) -> dict[str, object]:
    return {
        "kernel_image": "registry.example.invalid/calan/kernel:v1@sha256:" + "1" * 64,
        "extension_image": extension_image,
        "installer_image": "registry.example.invalid/calan/installer:v1@sha256:" + "3" * 64,
        "bootstrap_installer_image": "registry.example.invalid/calan/installer:v1-bootstrap@sha256:" + "5" * 64,
        "build_contract": {
            "platform": "linux/amd64",
            "required_extensions": ["siderolabs/qemu-guest-agent", "nvidia-container-toolkit"],
            "bootstrap_required_extensions": ["siderolabs/qemu-guest-agent", "grid-kmod-nvidia"],
            "serial_console_args": ["console=tty0", "console=ttyS0,115200"],
        },
    }


def test_builder_rejects_public_nvidia_extension_outputs() -> None:
    builder = load_builder()
    result = build_result("registry.example.invalid/calan/nonfree-kmod-nvidia-lts:v1@sha256:" + "2" * 64)
    try:
        builder.validate_result(result)
    except ValueError as error:
        assert "GRID/vGPU" in str(error)
    else:
        raise AssertionError("public NVIDIA extension output was accepted")


def test_builder_requires_a_distinct_bootstrap_installer_without_toolkit() -> None:
    builder = load_builder()
    for invalid in ("absent", "same-digest", "toolkit"):
        result = build_result()
        if invalid == "absent":
            result.pop("bootstrap_installer_image")
        elif invalid == "same-digest":
            result["bootstrap_installer_image"] = "registry.example.invalid/calan/installer:alias@sha256:" + "3" * 64
        else:
            result["build_contract"]["bootstrap_required_extensions"].append("nvidia-container-toolkit")
        try:
            builder.validate_result(result)
        except ValueError as error:
            assert "bootstrap" in str(error)
        else:
            raise AssertionError("unsafe bootstrap installer contract was accepted: " + invalid)
    builder.validate_result(build_result())


def test_builder_requires_serial_provenance_from_the_protected_imager() -> None:
    builder = load_builder()
    result = build_result()
    result.pop("build_contract")
    try:
        builder.validate_result(result)
    except ValueError as error:
        assert "build_contract" in str(error)
    else:
        raise AssertionError("build result without protected imager contract was accepted")


def test_builder_dry_run_validates_the_protected_build_contract() -> None:
    manifest = """gpu_model: test-gpu
vgpu_profile: test-profile
proxmox_version: test
host_vgpu_manager_branch: 550
talos_version: test
talos_kernel: test
guest_driver_branch: 550
license_reviewed: true
compatibility_reference: https://example.invalid/matrix
extension_source: protected fork
guest_driver_artifact_path: /protected/NVIDIA-Linux-grid.run
guest_driver_artifact_sha256: 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
nvenc_patch_enabled: false
talos_source_url: https://example.invalid/talos.git
talos_source_revision: 0123456789abcdef0123456789abcdef01234567
extensions_source_url: https://example.invalid/extensions.git
extensions_source_revision: 89abcdef0123456789abcdef0123456789abcdef
builder_workspace: /protected/workspace
builder_registry: registry.example.invalid/calan
build_result_path: /protected/result.json
extension_output_path: /protected/output.json
"""
    kernel_package = "registry.example.invalid/calan/kernel-package@sha256:" + "5" * 64
    manifest += "kernel_package_image: " + kernel_package + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".yml") as file:
        file.write(manifest)
        file.flush()
        result = subprocess.run(
            ["python3", ROOT / "talos/vgpu-extension/build.py", "--dry-run", file.name],
            capture_output=True,
            text=True,
        )
    assert result.returncode == 0, result.stderr
    assert "vgpu-kernel" in result.stdout
    assert "vgpu-extension" in result.stdout
    assert "vgpu-imager" in result.stdout
    assert result.stdout.count("PKG_KERNEL=" + kernel_package) == 3
    for invalid in ("", "registry.example.invalid/calan/kernel-package:mutable"):
        invalid_manifest = manifest.replace("kernel_package_image: " + kernel_package + "\n", "kernel_package_image: " + invalid + "\n")
        with tempfile.NamedTemporaryFile("w", suffix=".yml") as file:
            file.write(invalid_manifest)
            file.flush()
            rejected = subprocess.run(["python3", ROOT / "talos/vgpu-extension/build.py", "--dry-run", file.name], capture_output=True, text=True)
        assert rejected.returncode != 0
        assert "kernel_package_image" in rejected.stderr
        assert "vgpu-kernel" not in rejected.stdout


def test_provision_accepts_flat_or_grouped_ipv4_outputs() -> None:
    spec = importlib.util.spec_from_file_location("vgpu_provision", ROOT / "talos/vgpu-extension/provision.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.select_dhcp_address([["127.0.0.1"], ["10.10.0.197"]]) == "10.10.0.197"
    assert module.select_dhcp_address(["127.0.0.1", "10.10.0.197"]) == "10.10.0.197"
    assert module.select_dhcp_address([["10.10.0.182"], ["10.244.0.0", "10.244.0.1"]]) == "10.10.0.182"


def test_tofu_enables_qemu_agent_for_installer_dhcp_discovery() -> None:
    source = (ROOT / "tofu/vgpu-test/main.tf").read_text()
    variables = (ROOT / "tofu/vgpu-test/variables.tf").read_text()
    assert "enabled = var.vgpu_qemu_agent_enabled" in source
    assert 'variable "vgpu_qemu_agent_enabled"' in variables
    assert "default     = true" in variables
    assert 'variable "vgpu_test_network_bridge"' in variables
    assert "network_device" in source
    assert "bridge = var.vgpu_test_network_bridge" in source
    assert 'cpu {\n    cores = 2\n    type  = "host"\n  }' in source


def test_tofu_vgpu_hostpci_uses_provider_schema_names() -> None:
    main = read("tofu/vgpu-test/main.tf")
    assert 'machine   = "q35"' in main
    assert 'device  = "hostpci0"' in main
    assert 'mapping = "p400-vgpu"' in main


def test_template_reserves_disposable_vm_id_after_template_creation() -> None:
    template = (ROOT / "talos/vgpu-extension/template.py").read_text()
    assert '--next-vm-id-output' in template
    assert 'Proxmox cluster nextid did not reserve a distinct disposable VM ID' in template


def test_flux_gpu_fixture_has_a_suspended_opt_in_kustomization() -> None:
    fixture = read("kubernetes/clusters/talos/tests/vgpu-flux.yaml")
    infra = read("kubernetes/clusters/talos/infrastructure.yaml")
    assert "kind: Kustomization" in fixture
    assert "name: vgpu-test" in fixture
    assert "path: ./kubernetes/clusters/talos/tests/vgpu" in fixture
    assert "suspend: true" in fixture
    assert "vgpu-test" not in infra


if __name__ == "__main__":
    test_builder_requires_pinned_forks_and_records_immutable_outputs()
    test_builder_rejects_public_nvidia_extension_outputs()
    test_builder_requires_a_distinct_bootstrap_installer_without_toolkit()
    test_builder_requires_serial_provenance_from_the_protected_imager()
    test_builder_dry_run_validates_the_protected_build_contract()
    test_provision_accepts_flat_or_grouped_ipv4_outputs()
    test_tofu_enables_qemu_agent_for_installer_dhcp_discovery()
    test_tofu_vgpu_hostpci_uses_provider_schema_names()
    test_flux_gpu_fixture_has_a_suspended_opt_in_kustomization()
    print("Talos vGPU builder and Flux gate contract checks passed")
