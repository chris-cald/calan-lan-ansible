#!/usr/bin/env python3
"""Offline contracts for the guarded generic PKI role."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = (ROOT / "roles/pki/defaults/main.yml").read_text()
TASKS = (ROOT / "roles/pki/tasks/main.yml").read_text()

assert "pki_apply: false" in DEFAULTS
assert "pki_confirmation_value" in DEFAULTS
assert "pki_ca_key_path" in DEFAULTS
assert "pki_san_dns" in DEFAULTS
assert "ansible.builtin.command" in TASKS
assert "openssl" in TASKS
assert "delegate_to: localhost" in TASKS
assert "no_log: true" in TASKS
assert "CA:FALSE" in TASKS
assert "ansible.builtin.service" in TASKS
print("generic PKI role contract checks passed")
