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
SAFE_ISO = re.compile(r"^[A-Za-z0-9._-]+\.iso$")
SAFE_SUDO = "/usr/local/sbin/safe-sudo"


def protected_path(path: Path, name: str) -> None:
    if not path.is_absolute() or path.resolve().is_relative_to(ROOT):
        raise ValueError(f"{name} must be an absolute protected path outside this checkout")


def remote(target: str, argv: list[str], apply: bool, capture: bool = False) -> str:
    print("+", argv[0], "[arguments redacted]")
    if not apply:
        return ""
    command = ["sudo", "-n", SAFE_SUDO, *argv]
    result = subprocess.run(["ssh", target, shlex.join(command)], check=True, text=True, capture_output=capture)
    return result.stdout if capture else ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ssh-target", required=True)
    parser.add_argument("--installer-iso", type=Path, required=True)
    parser.add_argument("--disk-storage", default="local-lvm")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--next-vm-id-output", type=Path)
    parser.add_argument("--name", default="talos-installer-template")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirmation", default="")
    args = parser.parse_args()

    protected_path(args.installer_iso, "installer ISO")
    protected_path(args.output, "template ID output")
    if args.next_vm_id_output:
        protected_path(args.next_vm_id_output, "disposable VM ID output")
    if not args.installer_iso.is_file():
        raise ValueError("installer ISO output is absent")
    for name, value in (("disk storage", args.disk_storage), ("name", args.name)):
        if not SAFE.fullmatch(value):
            raise ValueError(f"{name} contains unsupported characters")
    if args.apply and args.confirmation != CONFIRMATION:
        raise ValueError(f"template mutation requires --confirmation {CONFIRMATION}")

    # qm nextid is Proxmox's collision-free allocator; never infer a VM ID.
    # Proxmox's cluster nextid resource is collision-free; never infer a VM ID.
    nextid_output = remote(args.ssh_target, ["pvesh-get", "/cluster/nextid"], args.apply, capture=True).strip()
    nextids = re.findall(r"(?<![0-9])[1-9][0-9]*(?![0-9])", nextid_output)
    template_id = nextids[0] if len(nextids) == 1 else ""
    if args.apply and not template_id:
        raise ValueError("Proxmox cluster nextid returned an invalid template ID")
    if not args.apply:
        template_id = "<allocated-by-qm-nextid>"

    iso_name = args.installer_iso.name
    if not SAFE_ISO.fullmatch(iso_name):
        raise ValueError("installer ISO name contains unsupported characters")
    remote_iso = f"/tmp/talos-installer-{template_id}.iso"
    print("+ scp [installer ISO redacted]")
    if args.apply:
        subprocess.run(["scp", str(args.installer_iso), f"{args.ssh_target}:{remote_iso}"], check=True)
    remote(args.ssh_target, ["qm-install-talos-iso", remote_iso, iso_name], args.apply)
    remote(args.ssh_target, ["qm-create-talos-template", template_id, args.name], args.apply)
    remote(args.ssh_target, ["qm-set-talos-disk", template_id, args.disk_storage], args.apply)
    remote(args.ssh_target, ["qm-set-talos-efi", template_id, args.disk_storage], args.apply)
    remote(args.ssh_target, ["qm-set-talos-installer", template_id, iso_name], args.apply)
    remote(args.ssh_target, ["qm-template", template_id], args.apply)
    remote(args.ssh_target, ["qm-verify-talos-template", template_id], args.apply)
    if args.apply:
        args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        args.output.write_text(template_id + "\n")
        args.output.chmod(0o600)
        if args.next_vm_id_output:
            next_vm_id = remote(args.ssh_target, ["pvesh-get", "/cluster/nextid"], True, capture=True).strip()
            if not re.fullmatch(r"[1-9][0-9]*", next_vm_id) or next_vm_id == template_id:
                raise ValueError("Proxmox cluster nextid did not reserve a distinct disposable VM ID")
            args.next_vm_id_output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            args.next_vm_id_output.write_text(next_vm_id + "\n")
            args.next_vm_id_output.chmod(0o600)
    print("clean installer-only template ready")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"template lifecycle failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
