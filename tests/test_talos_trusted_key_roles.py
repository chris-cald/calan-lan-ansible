#!/usr/bin/env python3
"""Offline contracts for protected PKI and Talos trusted module key roles."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_self_signed_pki_role_is_guarded_and_keeps_keys_outside_repo() -> None:
    defaults = read("roles/self_signed_pki/defaults/main.yml")
    guard = read("roles/self_signed_pki/tasks/guard.yml")
    tasks = read("roles/self_signed_pki/tasks/main.yml")
    readme = read("roles/self_signed_pki/README.md")

    assert "self_signed_pki_apply: false" in defaults
    assert "apply-self-signed-pki" in defaults
    assert "{{ lookup('env', 'HOME') }}/.local/state/calan-vgpu/pki" in defaults
    assert "self_signed_pki_private_key_mode: \"0600\"" in defaults
    assert "self_signed_pki_directory_mode: \"0700\"" in defaults
    assert "talos-module-signing" in defaults
    assert "self_signed_pki_base_directory is match('^/')" in guard
    assert "self_signed_pki_forbidden_directory" in defaults
    assert "self_signed_pki_base_directory is not match('^' ~ self_signed_pki_forbidden_directory ~ '(/|$)')" in guard
    assert "self_signed_pki_confirmation == self_signed_pki_confirmation_value" in guard
    assert "no_log: true" in tasks
    assert "- openssl" in tasks
    assert "- genrsa" in tasks
    assert "- req" in tasks
    assert "creates: \"{{ item.key_path }}\"" in tasks
    assert "creates: \"{{ item.cert_path }}\"" in tasks
    assert "private keys never enter the checkout" in readme


def test_talos_kernel_trusted_key_role_stages_cert_and_build_contract() -> None:
    defaults = read("roles/talos_kernel_trusted_key/defaults/main.yml")
    guard = read("roles/talos_kernel_trusted_key/tasks/guard.yml")
    tasks = read("roles/talos_kernel_trusted_key/tasks/main.yml")
    readme = read("roles/talos_kernel_trusted_key/README.md")

    assert "talos_kernel_trusted_key_apply: false" in defaults
    assert "apply-talos-kernel-trusted-key" in defaults
    assert "talos_kernel_trusted_key_build: false" in defaults
    assert "talos_kernel_trusted_key_signing_key_path" in defaults
    assert "talos_kernel_trusted_key_signing_cert_path" in defaults
    assert "talos_kernel_trusted_key_kernel_source_directory" in defaults
    assert "certs/calan-module-signing.x509" in defaults
    assert "CONFIG_SYSTEM_TRUSTED_KEYS" in tasks
    assert "CONFIG_MODULE_SIG_ALL=y" in tasks
    assert "CONFIG_MODULE_SIG_SHA512=y" in tasks
    assert "ansible.builtin.copy" in tasks
    assert "mode: \"0644\"" in tasks
    assert "no_log: true" in tasks
    assert "talos_kernel_trusted_key_forbidden_directory" in defaults
    assert "talos_kernel_trusted_key_signing_key_path is not match('^' ~ talos_kernel_trusted_key_forbidden_directory ~ '(/|$)')" in guard
    assert "talos_kernel_trusted_key_signing_cert_path is not match('^' ~ talos_kernel_trusted_key_forbidden_directory ~ '(/|$)')" in guard
    assert "talos_kernel_trusted_key_build_command" in defaults
    assert "argv: \"{{ talos_kernel_trusted_key_build_command }}\"" in tasks
    assert "talos_kernel_trusted_key_build | bool" in tasks
    assert "module signing key must be reused to sign external GRID modules" in readme


def test_trusted_key_playbook_composes_roles_with_protected_state() -> None:
    playbook = read("playbooks/talos-vgpu-trusted-key.yml")
    assert "hosts: localhost" in playbook
    assert "connection: local" in playbook
    assert "self_signed_pki" in playbook
    assert "talos_kernel_trusted_key" in playbook
    assert "talos_vgpu_protected_state" in playbook
    assert "talos_vgpu_protected_state is not match('^' ~ (playbook_dir | dirname) ~ '(/|$)')" in playbook


if __name__ == "__main__":
    test_self_signed_pki_role_is_guarded_and_keeps_keys_outside_repo()
    test_talos_kernel_trusted_key_role_stages_cert_and_build_contract()
    test_trusted_key_playbook_composes_roles_with_protected_state()
    print("Talos trusted key role contract checks passed")
