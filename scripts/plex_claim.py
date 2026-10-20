#!/usr/bin/env python3
"""Consume one protected Plex claim file and remove both source and Kubernetes Secret."""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIRMATION = "consume-plex-claim-after-platform-gates"
NAME = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")


def protected_path(path: Path, name: str) -> None:
    if not path.is_absolute() or path.resolve().is_relative_to(ROOT):
        raise ValueError(f"{name} must be a protected path outside this checkout")


def kubectl(kubeconfig: Path, argv: list[str], check: bool = True) -> None:
    subprocess.run(["kubectl", "--kubeconfig", str(kubeconfig), *argv], check=check)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--claim-file", type=Path, required=True)
    parser.add_argument("--namespace", default="plex")
    parser.add_argument("--secret", default="plex-claim")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirmation", default="")
    args = parser.parse_args()
    protected_path(args.kubeconfig, "kubeconfig")
    protected_path(args.claim_file, "claim file")
    if not NAME.fullmatch(args.namespace) or not NAME.fullmatch(args.secret):
        raise ValueError("namespace and secret must be DNS labels")
    if args.apply and args.confirmation != CONFIRMATION:
        raise ValueError(f"claim consumption requires --confirmation {CONFIRMATION}")
    if not args.claim_file.is_file():
        raise ValueError("claim file is absent")
    if not args.apply:
        print("would create, consume, and delete the ephemeral claim Secret")
        return 0

    created = False
    try:
        # --from-file keeps the token out of argv, logs, and this repository.
        kubectl(args.kubeconfig, ["-n", args.namespace, "create", "secret", "generic", args.secret, f"--from-file=claim={args.claim_file}"])
        created = True
        kubectl(args.kubeconfig, ["-n", args.namespace, "rollout", "restart", "deployment/plex"])
        kubectl(args.kubeconfig, ["-n", args.namespace, "rollout", "status", "deployment/plex", "--timeout=10m"])
    finally:
        if created:
            kubectl(args.kubeconfig, ["-n", args.namespace, "delete", "secret", args.secret, "--ignore-not-found=true"], check=False)
        args.claim_file.unlink(missing_ok=True)
    print("Plex claim consumed and removed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Plex claim handling failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
