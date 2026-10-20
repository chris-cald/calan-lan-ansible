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
SAFE = re.compile(r"^[A-Za-z0-9._/@:+-]+$")


def protected_path(path: Path, name: str) -> None:
    if not path.is_absolute() or path.resolve().is_relative_to(ROOT):
        raise ValueError(f"{name} must be an absolute protected path outside this checkout")


def remote(target: str, argv: list[str], apply: bool, capture: bool = False) -> str:
    print("+", argv[0], "[arguments redacted]")
    if not apply:
        return ""
    result = subprocess.run(["ssh", target, shlex.join(argv)], check=True, text=True, capture_output=capture)
    return result.stdout if capture else ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ssh-target", required=True)
    parser.add_argument("--installer-iso", type=Path, required=True)
    parser.add_argument("--disk-storage", default="local-lvm")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--name", default="talos-installer-template")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirmation", default="")
    args = parser.parse_args()

    protected_path(args.installer_iso, "installer ISO")
    protected_path(args.output, "template ID output")
    if not args.installer_iso.is_file():
        raise ValueError("installer ISO output is absent")
    for name, value in (("disk storage", args.disk_storage), ("name", args.name)):
        if not SAFE.fullmatch(value):
            raise ValueError(f"{name} contains unsupported characters")
    if args.apply and args.confirmation != CONFIRMATION:
        raise ValueError(f"template mutation requires --confirmation {CONFIRMATION}")

    # qm nextid is Proxmox's collision-free allocator; never infer a VM ID.
    template_id = remote(args.ssh_target, ["qm", "nextid"], args.apply, capture=True).strip()
    if args.apply and not re.fullmatch(r"[1-9][0-9]*", template_id):
        raise ValueError("qm nextid returned an invalid template ID")
    if not args.apply:
        template_id = "<allocated-by-qm-nextid>"

    remote_iso = f"/var/lib/vz/template/iso/{args.installer_iso.name}"
    print("+ scp [installer ISO redacted]")
    if args.apply:
        subprocess.run(["scp", str(args.installer_iso), f"{args.ssh_target}:{remote_iso}"], check=True)
    remote(args.ssh_target, ["qm", "create", template_id, "--name", args.name, "--machine", "q35", "--bios", "ovmf", "--agent", "enabled=1", "--scsihw", "virtio-scsi-single"], args.apply)
    remote(args.ssh_target, ["qm", "set", template_id, "--scsi0", f"{args.disk_storage}:32"], args.apply)
    remote(args.ssh_target, ["qm", "set", template_id, "--ide2", f"local:iso/{args.installer_iso.name},media=cdrom", "--boot", "order=ide2;scsi0"], args.apply)
    remote(args.ssh_target, ["qm", "template", template_id], args.apply)
    if args.apply:
        args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        args.output.write_text(template_id + "\n")
        args.output.chmod(0o600)
    print("clean installer-only template ready")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"template lifecycle failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
