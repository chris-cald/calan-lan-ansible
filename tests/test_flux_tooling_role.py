#!/usr/bin/env python3
"""Offline contract for guarded controller-local Flux bootstrap."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_flux_tooling_is_default_disabled_and_guarded() -> None:
    defaults = read("roles/flux_tooling/defaults/main.yml")
    tasks = read("roles/flux_tooling/tasks/main.yml")
    assert "flux_tooling_apply: false" in defaults
    assert "flux_tooling_confirmation: \"\"" in defaults
    assert "flux_bootstrap_apply: false" in defaults
    assert "flux_bootstrap_confirmation: \"\"" in defaults
    assert "ansible.builtin.package" in tasks
    assert "- bootstrap" in tasks and "- git" in tasks
    assert "no_log: true" in tasks


def test_flux_tooling_playbook_is_controller_local() -> None:
    playbook = read("playbooks/flux-tooling.yml")
    assert "hosts: localhost" in playbook
    assert "connection: local" in playbook
    assert "flux_tooling" in playbook


if __name__ == "__main__":
    test_flux_tooling_is_default_disabled_and_guarded()
    test_flux_tooling_playbook_is_controller_local()
    print("Flux tooling role contract checks passed")
