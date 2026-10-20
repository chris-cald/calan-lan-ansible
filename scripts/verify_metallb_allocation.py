#!/usr/bin/env python3
"""Verify one LoadBalancer service received an address from the reserved pool."""

from __future__ import annotations

import argparse
import ipaddress
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def protected_path(path: Path) -> None:
    if not path.is_absolute() or path.resolve().is_relative_to(ROOT):
        raise ValueError("--kubeconfig must be a protected path outside this checkout")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--service", required=True)
    parser.add_argument("--pool", required=True)
    args = parser.parse_args()
    protected_path(args.kubeconfig)
    pool = ipaddress.ip_network(args.pool, strict=False)
    raw = subprocess.check_output(
        ["kubectl", "--kubeconfig", str(args.kubeconfig), "-n", args.namespace, "get", "service", args.service, "-o", "json"],
        text=True,
    )
    ingress = json.loads(raw).get("status", {}).get("loadBalancer", {}).get("ingress", [])
    addresses = [entry.get("ip") for entry in ingress if isinstance(entry.get("ip"), str)]
    if len(addresses) != 1 or ipaddress.ip_address(addresses[0]) not in pool:
        raise ValueError("LoadBalancer allocation is absent or outside the reserved pool")
    print("LoadBalancer allocation verified")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        print(f"MetalLB allocation verification failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
