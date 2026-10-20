#!/usr/bin/env python3
"""Write a one-host protected Ansible inventory from an active NetBox device."""

import argparse
import ipaddress
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--device", required=True)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.output.is_absolute() or args.output.resolve().is_relative_to(ROOT):
        raise ValueError("--output must be an absolute protected path outside this checkout")
    base_url = args.url.rstrip("/") + "/"
    query = urllib.parse.urlencode({"name": args.device, "status": "active", "limit": 2})
    token = os.environ.get("NETBOX_TOKEN", "")
    if not token:
        raise ValueError("NETBOX_TOKEN is required")
    scheme = "Bearer" if token.startswith("nbt_") else "Token"
    request = urllib.request.Request(
        urllib.parse.urljoin(base_url, "api/dcim/devices/") + "?" + query,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"{scheme} {token}",
            "User-Agent": "calan-netbox-vgpu-inventory/1",
        },
    )
    with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310
        payload = json.load(response)

    devices = [device for device in payload.get("results", []) if device.get("name") == args.device]
    if len(devices) != 1:
        raise ValueError(f"expected one active NetBox device named {args.device!r}, found {len(devices)}")

    address = devices[0].get("primary_ip4") or devices[0].get("primary_ip")
    if isinstance(address, dict):
        address = address.get("address")
    if not isinstance(address, str):
        raise ValueError(f"NetBox device {args.device!r} has no primary IP")
    host = str(ipaddress.ip_interface(address).ip)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(f"[all]\n{args.device} ansible_host={host}\n")
    args.output.chmod(0o600)
    print(args.device)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError) as error:
        print(f"NetBox inventory resolution failed: {error}", file=sys.stderr)
        raise SystemExit(1)
