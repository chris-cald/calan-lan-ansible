#!/usr/bin/env python3
"""Offline contract checks for the Talos/MetalLB foundation."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_flux_substitution_root_has_no_vm_lifecycle_provider() -> None:
    versions = read("tofu/talos/versions.tf")
    assert 'source  = "hashicorp/kubernetes"' in versions
    assert 'source  = "e-breuninger/netbox"' in versions
    assert "bpg/proxmox" not in versions
    assert "siderolabs/talos" not in versions
    assert not (ROOT / "tofu/talos/proxmox.tf").exists()


def test_vanilla_talos_bootstrap_root_is_guarded_and_gpu_free() -> None:
    versions = read("tofu/talos-bootstrap/versions.tf")
    variables = read("tofu/talos-bootstrap/variables.tf")
    main = read("tofu/talos-bootstrap/main.tf")
    outputs = read("tofu/talos-bootstrap/outputs.tf")
    assert 'source  = "bpg/proxmox"' in versions
    assert 'source  = "siderolabs/talos"' in versions
    assert 'version = "0.114.0"' in versions
    assert 'version = "0.11.0"' in versions
    for required in (
        'variable "installer_url"',
        'variable "installer_sha256"',
        'variable "talos_bootstrap_apply"',
        'default     = false',
        'variable "talos_bootstrap_confirmation"',
    ):
        assert required in variables
    for required in (
        'resource "proxmox_download_file" "installer"',
        'resource "proxmox_virtual_environment_vm" "controlplane"',
        'resource "talos_machine_secrets" "this"',
        'resource "talos_machine_configuration_apply" "controlplane"',
        'resource "talos_machine_bootstrap" "this"',
        'resource "talos_cluster_kubeconfig" "this"',
        'var.talos_bootstrap_apply && var.talos_bootstrap_confirmation == "apply-talos-bootstrap"',
        'prevent_destroy = true',
        'floating  = 0',
        'allowSchedulingOnControlPlanes = true',
        'config_patches = concat(var.machine_config_patches, [',
    ):
        assert required in main
    configuration_apply = main.split('resource "talos_machine_configuration_apply" "controlplane" {', 1)[1]
    assert "prevent_destroy = true" in configuration_apply
    assert 'output "kubeconfig"' in outputs
    assert 'output "talosconfig"' in outputs
    assert all(forbidden not in main.lower() for forbidden in ("nvidia", "vgpu", "mdev"))


def test_netbox_is_the_only_pool_source() -> None:
    netbox = read("tofu/talos/netbox.tf")
    variables = read("tofu/talos/variables.tf")
    assert 'data "netbox_prefix" "metallb"' in netbox
    assert "tag = var.metallb_netbox_tag" in netbox
    assert 'METALLB_POOL_CIDR = data.netbox_prefix.metallb.prefix' in netbox
    assert 'variable "netbox_url"' in variables
    assert 'variable "netbox_api_token"' in variables
    assert "sensitive   = true" in variables


def test_default_cluster_composition_defers_vgpu_proof() -> None:
    cluster = read("kubernetes/clusters/talos/kustomization.yaml")
    assert "- infrastructure.yaml" in cluster
    assert "- apps.yaml" in cluster
    assert "plex-proof.yaml" not in cluster


def test_metallb_uses_flux_substitution_and_l2() -> None:
    pool = read("kubernetes/clusters/talos/infrastructure/metallb/config/address-pool.yaml")
    advertisement = read("kubernetes/clusters/talos/infrastructure/metallb/config/l2-advertisement.yaml")
    config = read("kubernetes/clusters/talos/infrastructure.yaml")
    assert "kind: IPAddressPool" in pool
    assert "- ${METALLB_POOL_CIDR}" in pool
    assert "kind: L2Advertisement" in advertisement
    assert "dependsOn:" in config
    assert "metallb-release" in config
    assert "metallb-config" in config
    assert "substituteFrom:" in config
    assert "metallb-address-pool" in config


def test_flux_substitution_apply_is_default_disabled() -> None:
    netbox = read("tofu/talos/netbox.tf")
    variables = read("tofu/talos/variables.tf")
    assert 'variable "apply"' in variables
    assert "default     = false" in variables
    assert 'variable "confirmation"' in variables
    assert "count = var.apply ? 1 : 0" not in netbox
    assert "var.apply && var.confirmation == \"apply-talos-flux-substitutions\"" in netbox


def test_topology_and_state_are_not_committed() -> None:
    tracked = "\n".join(path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*") if path.is_file())
    assert "terraform.tfstate" not in tracked
    assert "*.tfvars" in read(".gitignore")


if __name__ == "__main__":
    test_flux_substitution_root_has_no_vm_lifecycle_provider()
    test_vanilla_talos_bootstrap_root_is_guarded_and_gpu_free()
    test_netbox_is_the_only_pool_source()
    test_default_cluster_composition_defers_vgpu_proof()
    test_metallb_uses_flux_substitution_and_l2()
    test_flux_substitution_apply_is_default_disabled()
    test_topology_and_state_are_not_committed()
    print("Talos foundation contract checks passed")
