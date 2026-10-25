#!/usr/bin/env python3
"""Resolve a Talos QEMU-agent boot ISO from a file, version, or latest release."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATEST_URL = "https://api.github.com/repos/siderolabs/talos/releases/latest"
# Image Factory schematic: qemu guest agent plus both local and Proxmox serial consoles.
QEMU_AGENT_SERIAL_SCHEMATIC = "18f97ad95b3a8f71048b7500756d65413db4bfdbe38dc71ccc1415770af06a33"


def protected(path: Path, name: str) -> None:
    if not path.is_absolute() or path.resolve().is_relative_to(ROOT):
        raise ValueError(f"{name} must be an absolute protected path outside this checkout")


def factory_iso_url(version: str) -> str:
    return f"https://factory.talos.dev/image/{QEMU_AGENT_SERIAL_SCHEMATIC}/{version}/metal-amd64.iso"


def resolve(output: Path, source: Path | None, version: str | None, fetch) -> dict[str, str]:
    protected(output, "output")
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if source:
        protected(source, "source")
        if not source.is_file():
            raise ValueError("specified Talos ISO file is absent")
        shutil.copyfile(source, output)
        resolved = {"source": "file", "version": version or "unspecified"}
    else:
        if not version:
            version = json.loads(fetch(LATEST_URL))["tag_name"]
        if not isinstance(version, str) or not version.startswith("v"):
            raise ValueError("Talos latest release did not provide a version tag")
        output.write_bytes(fetch(factory_iso_url(version)))
        resolved = {"source": "factory-qemu-agent", "version": version}
    output.chmod(0o600)
    resolved["sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--version")
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    if args.file and args.version:
        raise ValueError("use either --file or --version, not both")

    def fetch(url: str) -> bytes:
        if url == LATEST_URL:
            request = urllib.request.Request(url, headers={"User-Agent": "calan-talos-iso-resolver/1"})
            with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
                return response.read()
        return subprocess.run(
            ["curl", "--fail", "--location", "--proto", "=https", "--silent", url],
            check=True,
            capture_output=True,
        ).stdout

    result = resolve(args.output, args.file, args.version, fetch)
    record = args.record or args.output.with_suffix(args.output.suffix + ".json")
    protected(record, "record")
    record.write_text(json.dumps(result, sort_keys=True) + "\n")
    record.chmod(0o600)
    print("Talos QEMU-agent ISO resolved")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, json.JSONDecodeError, urllib.error.URLError) as error:
        print(f"Talos ISO resolution failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
