#!/usr/bin/env python3
"""Offline contract for the ordered Proxmox-to-Plex vGPU rebuild."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_rebuild_is_serial_and_keeps_netbox_inventory_protected() -> None:
    assert "serial: 1" in read("playbooks/proxmox-vgpu.yml")
    runbook = read("vgpu-e2e-runbook.sh")
    assert "netbox.netbox.nb_inventory" in runbook
    assert "ansible-inventory" in runbook
    assert "netbox.netbox" in read("collections/requirements.yml")


def test_validation_matrix_runs_the_vgpu_and_talos_contracts() -> None:
    matrix = read("tests/run_validation_matrix.sh")
    for test in (
        "test_vgpu_e2e_runbook.py",
        "test_vgpu_talos_lifecycle.py",
        "test_talos_foundation.py",
        "test_vgpu_rebuild_layers.py",
    ):
        assert test in matrix


def test_mdev_is_reconciled_before_the_detached_first_vm_lifecycle() -> None:
    tasks = read("roles/proxmox_vgpu_mdev/tasks/main.yml")
    assert "Remove conflicting mediated-device definition" in tasks
    assert "mdevctl, undefine" in tasks
    tofu = read("tofu/vgpu-test/main.tf")
    assert "dynamic \"hostpci\"" in tofu
    assert "var.vgpu_mdev_attach" in tofu
    assert "node_name    = var.vgpu_test_node_name" in tofu
    assert "datastore_id = var.vgpu_test_clone_storage" in tofu


def test_template_build_extensions_and_claims_are_explicitly_guarded() -> None:
    template = read("talos/vgpu-extension/template.py")
    for required in ("--installer-iso", "pvesh-get", "--disk-storage", "scp", "--confirmation", "qm", "template"):
        assert required in template
    assert "--template-vm-id" not in template
    runbook = read("vgpu-e2e-runbook.sh")
    assert "TALOS_INSTALLER_ISO" in runbook
    assert "TALOS_TEMPLATE_STORAGE" in runbook
    assert "VGPU_TEMPLATE_" not in runbook
    builder = read("talos/vgpu-extension/build.py")
    for extension in ("siderolabs/qemu-guest-agent", "nvidia-container-toolkit"):
        assert extension in builder
    metallb = read("scripts/verify_metallb_allocation.py")
    assert "ipaddress.ip_network" in metallb
    claim = read("scripts/plex_claim.py")
    for required in ("--from-file", "unlink", "kubectl", "delete", "secret"):
        assert required in claim
    runbook = read("vgpu-e2e-runbook.sh")
    for required in ("template.py", "verify_metallb_allocation.py", "plex_claim.py"):
        assert required in runbook


def test_runbook_orders_guest_checks_before_mdev_attachment_and_records_gates() -> None:
    runbook = read("vgpu-e2e-runbook.sh")
    assert "--verify-maintenance-api" in runbook
    assert "--verify-installed-disk-boot" in runbook
    assert "vgpu_mdev_attach=true" in runbook
    assert runbook.index("--verify-installed-disk-boot") < runbook.index("vgpu_mdev_attach=true")
    assert "scripts/vgpu_layer_evidence.py" in runbook
    assert "flux wait --for=condition=ready gitrepositories" in runbook


def test_flux_metallb_and_vgpu_proof_have_explicit_single_node_gates() -> None:
    metallb = read("kubernetes/clusters/talos/infrastructure/metallb/release/helmrelease.yaml")
    for component in ("controller", "speaker", "frr"):
        assert component in metallb
        assert "operator: Exists" in metallb
    infrastructure = read("kubernetes/clusters/talos/infrastructure.yaml")
    assert "wait: true" in infrastructure
    baseline_service = read("kubernetes/clusters/talos/apps/plex/service.yaml")
    proof = "\n".join(
        read(path)
        for path in (
            "kubernetes/clusters/talos/apps/plex-proof/deployment.yaml",
            "kubernetes/clusters/talos/apps/plex-proof/pvc.yaml",
            "kubernetes/clusters/talos/apps/plex-proof/service.yaml",
        )
    )
    assert "type: LoadBalancer" in baseline_service
    for required in ("nvidia.com/gpu", "volumeName: plex-proof-config", "type: LoadBalancer"):
        assert required in proof


if __name__ == "__main__":
    test_rebuild_is_serial_and_keeps_netbox_inventory_protected()
    test_validation_matrix_runs_the_vgpu_and_talos_contracts()
    test_mdev_is_reconciled_before_the_detached_first_vm_lifecycle()
    test_template_build_extensions_and_claims_are_explicitly_guarded()
    test_runbook_orders_guest_checks_before_mdev_attachment_and_records_gates()
    test_flux_metallb_and_vgpu_proof_have_explicit_single_node_gates()
    print("vGPU rebuild layer contract checks passed")
