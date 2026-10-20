#!/usr/bin/env python3
"""Offline contract for guarded vanilla-Proxmox vGPU roles."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_host_role_is_default_disabled_and_requires_verified_artifacts() -> None:
    defaults = read("roles/proxmox_vgpu_host/defaults/main.yml")
    guard = read("roles/proxmox_vgpu_host/tasks/guard.yml")
    tasks = read("roles/proxmox_vgpu_host/tasks/main.yml")
    assert "proxmox_vgpu_host_apply: false" in defaults
    assert "proxmox_vgpu_host_confirmation" in guard
    assert "proxmox_vgpu_host_manager_sha256" in guard
    assert "proxmox_vgpu_host_unlock_sha256" not in guard
    assert "ansible.builtin.apt" in tasks
    assert "ansible.builtin.stat" in tasks
    assert "ansible.builtin.git" not in tasks
    assert "cargo build" not in tasks


def test_host_role_uses_namespaced_facts_and_verifies_manager_sha256() -> None:
    defaults = read("roles/proxmox_vgpu_host/defaults/main.yml")
    tasks = read("roles/proxmox_vgpu_host/tasks/main.yml")
    handlers = read("roles/proxmox_vgpu_host/handlers/main.yml")
    expected = hashlib.sha256(b"verified manager artifact").hexdigest().upper()

    assert "ansible_facts['kernel']" in defaults
    assert "ansible_kernel" not in defaults
    assert tasks.count("ansible_facts['processor']") == 2
    assert "ansible_processor" not in tasks
    assert "checksum: \"{{ proxmox_vgpu_host_manager_sha256 }}\"" not in tasks
    assert "checksum_algorithm: sha256" in tasks
    assert "proxmox_vgpu_host_manager_stage.stat.checksum ==" in tasks
    assert "proxmox_vgpu_host_manager_artifact.stat.checksum ==" in tasks
    assert "Derive NVIDIA vGPU Manager version from verified artifact" in tasks
    assert "Check installed NVIDIA vGPU Manager DKMS status" in tasks
    assert "Require NVIDIA vGPU Manager installation version" in tasks
    assert "Require NVIDIA vGPU Manager installation status" in tasks
    assert "creates: \"/var/lib/proxmox-vgpu-host/manager-" not in tasks
    assert "proxmox_vgpu_host_manager_dkms_installed" in tasks
    assert "proxmox_vgpu_host_manager_sha256 | lower" in tasks
    assert "TERM: dumb" in tasks
    assert "--ui=none" in tasks
    assert "--no-questions" in tasks
    assert "Apply pending boot configuration before Manager installation" in tasks
    assert "ansible.builtin.meta: flush_handlers" in tasks
    assert "Check whether Nouveau is loaded" in tasks
    assert "Rebuild initramfs after disabling loaded Nouveau" in tasks
    assert "Reboot after disabling loaded Nouveau" in tasks
    assert "Refresh facts after boot configuration" in tasks
    assert "Select the matching header package" in tasks
    assert "proxmox-headers-{{ ansible_facts['kernel'] }}" in tasks
    assert "'pve-headers-' ~ ansible_facts['kernel']" in tasks
    assert "Install headers for the running kernel" in tasks
    assert "/lib/modules/{{ ansible_facts['kernel'] }}/build" in tasks
    assert "follow: true" in tasks
    assert "proxmox_vgpu_host_reboot_required: false" in defaults
    assert "Mark reboot required after host configuration changes" in tasks
    assert "Mark reboot required after NVIDIA vGPU Manager installation" in tasks
    assert "Reboot Proxmox vGPU host before Manager installation" in tasks
    assert "Reboot Proxmox vGPU host after NVIDIA vGPU Manager installation" in tasks
    assert "Reboot Proxmox vGPU host" not in handlers
    assert "Enable and start NVIDIA vGPU services" in tasks
    assert "nvidia-vgpud.service" in tasks
    assert "nvidia-vgpu-mgr.service" in tasks
    assert hashlib.sha256(b"verified manager artifact").hexdigest() == expected.lower()
    assert hashlib.sha256(b"different artifact").hexdigest() != expected.lower()

    staged_copy = tasks.index("Stage NVIDIA vGPU Manager artifact")
    staged_digest = tasks.index("Calculate staged NVIDIA vGPU Manager artifact digest")
    staged_verify = tasks.index("Verify staged NVIDIA vGPU Manager artifact")
    installed_copy = tasks.index("Install verified NVIDIA vGPU Manager artifact")
    installed_digest = tasks.index("Calculate installed NVIDIA vGPU Manager artifact digest")
    installed_verify = tasks.index("Verify installed NVIDIA vGPU Manager artifact")
    manager_version = tasks.index("Derive NVIDIA vGPU Manager version from verified artifact")
    manager_dkms_check = tasks.index("Check installed NVIDIA vGPU Manager DKMS status")
    manager_dkms_require = tasks.index("Require NVIDIA vGPU Manager installation status")
    installer = tasks.index("Install NVIDIA vGPU Manager")
    blacklist = tasks.index("Blacklist nouveau")
    flush_handlers = tasks.index("Apply pending boot configuration before Manager installation")
    nouveau_check = tasks.index("Check whether Nouveau is loaded")
    refreshed_facts = tasks.index("Refresh facts after boot configuration")
    select_headers = tasks.index("Select the matching header package")
    running_headers = tasks.index("Install headers for the running kernel")
    assert blacklist < flush_handlers < nouveau_check < refreshed_facts < select_headers < running_headers < staged_copy < staged_digest < staged_verify < installed_copy < installed_digest < installed_verify < manager_version < manager_dkms_check < manager_dkms_require < installer


def test_mdev_role_is_separate_and_idempotent() -> None:
    defaults = read("roles/proxmox_vgpu_mdev/defaults/main.yml")
    guard = read("roles/proxmox_vgpu_mdev/tasks/guard.yml")
    tasks = read("roles/proxmox_vgpu_mdev/tasks/main.yml")
    assert "proxmox_vgpu_mdev_apply: false" in defaults
    assert "proxmox_vgpu_mdev_parent" in guard
    assert "proxmox_vgpu_mdev_type" in guard
    assert "proxmox_vgpu_mdev_uuid" in guard
    assert "- define" in tasks
    assert "proxmox_vgpu_mdev_definition.stdout | trim | length == 0" in tasks
    assert "start, --uuid" in tasks


def test_playbook_requires_a_protected_inventory_and_typed_confirmation() -> None:
    playbook = read("playbooks/proxmox-vgpu.yml")
    assert "proxmox_vgpu_inventory" in playbook
    assert "ansible_inventory_sources" in playbook
    assert "proxmox_vgpu_host" in playbook
    assert "proxmox_vgpu_unlock" in playbook
    assert "proxmox_vgpu_mdev" in playbook


if __name__ == "__main__":
    test_host_role_is_default_disabled_and_requires_verified_artifacts()
    test_host_role_uses_namespaced_facts_and_verifies_manager_sha256()
    test_mdev_role_is_separate_and_idempotent()
    test_playbook_requires_a_protected_inventory_and_typed_confirmation()
    print("Proxmox vGPU role contract checks passed")
