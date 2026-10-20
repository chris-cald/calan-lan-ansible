#!/usr/bin/env python3
"""Create one clean, installer-only Talos Proxmox template through declared automation."""

from __future__ import annotations

import argparse
import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIRMATION = "build-clean-talos-installer-template"
SAFE_REMOTE_VALUE = re.compile(r"^[A-Za-z0-9._/@:+-]+$")


def protected_path(value: str, name: str) -> str:
    path = Path(value)
    if not path.is_absolute() or path.resolve().is_relative_to(ROOT):
        raise ValueError(f"{name} must be an absolute protected path outside this checkout")
    if not SAFE_REMOTE_VALUE.fullmatch(value):
        raise ValueError(f"{name} contains unsupported characters")
    return value


def run(target: str, argv: list[str], apply: bool) -> None:
    print("+", argv[0], "[arguments redacted]")
    if apply:
        subprocess.run(["ssh", target, shlex.join(argv)], check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ssh-target", required=True)
    parser.add_argument("--template-vm-id", type=int, required=True)
    parser.add_argument("--installer-iso", required=True)
    parser.add_argument("--storage", required=True)
    parser.add_argument("--name", default="talos-installer-template")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirmation", default="")
    args = parser.parse_args()

    if args.template_vm_id <= 0:
        raise ValueError("--template-vm-id must be positive")
    protected_path(args.installer_iso, "installer ISO")
    for name, value in (("storage", args.storage), ("name", args.name)):
        if not SAFE_REMOTE_VALUE.fullmatch(value):
            raise ValueError(f"{name} contains unsupported characters")
    if args.apply and args.confirmation != CONFIRMATION:
        raise ValueError(f"template mutation requires --confirmation {CONFIRMATION}")

    # Fail closed: an existing ID might be a configured Talos clone, never replace it.
    run(args.ssh_target, ["qm", "status", str(args.template_vm_id)], False)
    if args.apply:
        exists = subprocess.run(
            ["ssh", args.ssh_target, "qm", "status", str(args.template_vm_id)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0
        if exists:
            raise ValueError("template VM ID already exists; refuse to replace a possibly configured disk")

    run(args.ssh_target, ["qm", "create", str(args.template_vm_id), "--name", args.name, "--machine", "q35", "--bios", "ovmf", "--agent", "enabled=1", "--scsihw", "virtio-scsi-single"], args.apply)
    run(args.ssh_target, ["qm", "set", str(args.template_vm_id), "--scsi0", f"{args.storage}:32"], args.apply)
    run(args.ssh_target, ["qm", "set", str(args.template_vm_id), "--ide2", f"{args.installer_iso},media=cdrom", "--boot", "order=ide2;scsi0"], args.apply)
    run(args.ssh_target, ["qm", "template", str(args.template_vm_id)], args.apply)
    print("clean installer-only template ready")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"template lifecycle failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
