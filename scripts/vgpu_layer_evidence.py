#!/usr/bin/env python3
"""Write a safe, per-layer vGPU acceptance record outside the checkout."""

from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--layer", required=True)
    parser.add_argument("--status", choices=("passed", "failed"), required=True)
    parser.add_argument("--command", required=True)
    parser.add_argument("--exit-status", type=int, required=True)
    parser.add_argument("--reset", required=True)
    parser.add_argument("--next-gate", required=True)
    args = parser.parse_args()

    if not args.directory.is_absolute() or args.directory.resolve().is_relative_to(ROOT):
        raise ValueError("--directory must be a protected path outside this checkout")
    if "\n" in "".join((args.layer, args.command, args.reset, args.next_gate)):
        raise ValueError("evidence fields must be single-line")

    args.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    record = args.directory / f"{args.layer}.txt"
    record.write_text(
        f"layer={args.layer}\nstatus={args.status}\ncommand={args.command}\n"
        f"exit_status={args.exit_status}\nreset={args.reset}\nnext_gate={args.next_gate}\n"
    )
    record.chmod(0o600)
    print(record)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"evidence capture failed: {error}", file=__import__("sys").stderr)
        raise SystemExit(1)
